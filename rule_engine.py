import re
import rstr
import os
from fixer.pattern_rules import pattern_rule_map
from fixer.xml_utils import find_element_near_line
from lxml import etree
from fixer.external_rules import VALID_VALUES
from lxml.etree import QName

# === find element ===
def find_element_at_line(root, target_line):
    for elem in root.iter():
        if hasattr(elem, 'sourceline') and elem.sourceline == target_line:
            return elem
    return None

def find_element_by_tag(root, tag_name):
    # Support both with and without namespaces
    return root.findall(f".//{{*}}{tag_name}")

def find_element_near_line_basic(root, tag, line, delta=5):
    closest = None
    min_diff = float('inf')
    for elem in root.iter(tag):
        if elem.sourceline:
            diff = abs(elem.sourceline - line)
            if diff <= delta and diff < min_diff:
                closest = elem
                min_diff = diff
    return closest

def find_element_near_line_namespace_sensitive(root, localname, line, window=5):
    candidates = []
    for elem in root.iter():
        elem_line = elem.sourceline
        if elem_line is not None and abs(elem_line - line) <= window:
            if etree.QName(elem).localname == localname:
                candidates.append((abs(elem_line - line), elem))
    if candidates:
        return sorted(candidates, key=lambda x: x[0])[0][1]
    return None

def find_element_by_localname(root, tag_name):
    for elem in root.iter():
        if etree.QName(elem.tag).localname == tag_name:
            return elem
    return None

def apply_rules(tree, root, errors):
    updated = False
    fixed_count = 0
    fixed_messages = set()
    unmatched_errors = []
    for error in errors:
        message = error['message']
        line = error['line']
        column = error['column']
        matched = False
        for rule in pattern_rule_map:
            match = re.search(rule["pattern"], message)
            if match:
                matched = True
                tag = match.group(1) if match.groups() else "?"
                fix_func = globals().get(rule["action"])
                if fix_func:
                    print(f"Applying: {rule['action']} on <{tag}> at line {line}")
                    try:
                        from inspect import signature
                        params = signature(fix_func).parameters
                        if len(params) == 6:
                            changed = fix_func(tree, root, line, column, match, message)
                        else:
                            changed = fix_func(tree, root, line, column, match)
                        if changed:
                            print(f"Successfully rectified error: '{message}' at line {line}")
                            updated = True
                            fixed_count += 1
                            fixed_messages.add(message)
                        else:
                            print(f"Could not fix: '{message}' at line {line}")
                    except Exception as e:
                        print(f"Exception while applying {rule['action']} on <{tag}> at line {line}: {e}")
                else:
                    print(f"Fix function '{rule['action']}' not found for rule: {rule['pattern']}")
                break
        if not matched:
            unmatched_errors.append(error)
    # Report any messages that weren't matched or fixed
    if unmatched_errors:
        print("\nRemaining Unmatched Errors:")
        for e in unmatched_errors:
            print(f"No matching rule for: '{e['message']}' at line {e['line']}")
    print(f"\nFix Summary: {fixed_count}/{len(errors)} errors fixed.")
    return fixed_count

def extract_tag_from_message(message):
    """
    Extracts tag name from error message like:
    "Element 'ApprovedFor' cannot have character [children]..."
    """
    match = re.search(r"Element '(\w+)'", message)
    if match:
        return match.group(1)
    return None

# === FIX FUNCTIONS ===
def replace_invalid_element_with_expected(tree, root, line, column, match, message=None):
    try:
        invalid_tag = match.group(1)
        expected_list_str = match.group(2)
        # Clean and split expected tags
        expected_tags = [tag.strip().strip("'").strip('"') for tag in expected_list_str.split(',') if tag.strip()]
        if not expected_tags:
            print(f"No valid replacement tags found in match: {expected_list_str}")
            return False
        # Find the invalid element
        element = find_element_near_line(root, tag=invalid_tag, line=line)
        if element is None:
            print(f"Could not find <{invalid_tag}> near line {line}")
            return False
        # Try each expected tag until one works
        for full_tag in expected_tags:
            if ':' in full_tag:
                # Handle case like '"http://www.autocare.org":PriceSheetNumber'
                ns_uri, local_name = full_tag.split(':', 1)
                ns_uri = ns_uri.strip('"').strip("'")
                new_tag = f"{{{ns_uri}}}{local_name}"
            elif full_tag.startswith('{') and '}' in full_tag:
                # Already in {namespace}tag format
                new_tag = full_tag
            else:
                # No namespace
                new_tag = full_tag
            try:
                # Attempt to assign the new tag
                element.tag = new_tag
                print(f"Replaced <{invalid_tag}> with <{new_tag}> at line {line}")
                return True
            except ValueError as ve:
                print(f"Skipped invalid tag '{full_tag}': {ve}")
                continue
        print(f"All replacement attempts failed for <{invalid_tag}>")
        return False
    except Exception as e:
        print(f"Error in replace_invalid_element_with_expected: {e}")
        return False

def replace_invalid_element_with_namespaced_expected(tree, root, line, column, match, message=None):
    try:
        invalid_tag = match.group(1)
        namespace = match.group(2)
        expected_tag = match.group(3)
        # Find the invalid element near the given line
        element = find_element_near_line(root, tag=invalid_tag, line=line)
        if element is None:
            print(f"Could not find <{invalid_tag}> near line {line}")
            return False
        replacement_tag = f"{{{namespace}}}{expected_tag}"
        print(f"Replacing <{invalid_tag}> with namespaced <{replacement_tag}> at line {line}")
        element.tag = replacement_tag
        return True
    except Exception as e:
        print(f"Error in replace_invalid_element_with_namespaced_expected: {e}")
        return False

def fix_element_only_content(tree, root, line, column, match):
    target_tag = extract_tag_from_message(match.group(0)) or match.group(1)
    element = find_element_near_line(root, target_tag, line)
    if element is not None:
        if element.text and element.text.strip():
            print(f"Removing inner text from <{target_tag}> at line {line}")
            element.text = None
            return True
        else:
            print(f"No text found in <{target_tag}> to remove at line {line}")
    else:
        print(f"Could not find <{target_tag}> near line {line}")
    return False

def add_missing_attribute(tree, root, line, column, match, full_message=None):
    try:
        required_attr = None
        target_tag = None
        if full_message:
            # Try all known message formats
            patterns = [
                r"Attribute '(\w+)' must appear on element '(\w+)'",                     # Your original format
                r"Element '(\w+)' is missing required attribute '(\w+)'",               # Alternate format
                r"Element '(\w+)': The attribute '(\w+)' is required but missing\.?",   # Another format
            ]
            for pattern in patterns:
                m = re.search(pattern, full_message)
                if m:
                    # Dynamically determine order
                    if "Attribute" in pattern:
                        required_attr, target_tag = m.group(1), m.group(2)
                    else:
                        target_tag, required_attr = m.group(1), m.group(2)
                    break
        else:
            # Fallback: match group fallback (keeps your original support)
            required_attr = match.group(1)
            target_tag = match.group(2)
        if not required_attr or not target_tag:
            print("Could not determine required attribute or target tag.")
            return False
        print(f"Looking to add missing attribute '{required_attr}' to <{target_tag}>")
        # First attempt: simple near-line
        element = find_element_near_line_basic(root, target_tag, line)
        # Second: namespace-aware near-line
        if element is None:
            element = find_element_near_line_namespace_sensitive(root, target_tag, line)
        # Fallback: search all elements by localname
        if element is None:
            print(f"Falling back to global search for <{target_tag}>")
            candidates = [el for el in root.iter() if etree.QName(el.tag).localname == target_tag]
            if candidates:
                # Try to choose the one closest to the error line
                element = min(
                    candidates,
                    key=lambda el: abs((el.sourceline or 0) - (line or 0))
                )
        if element is not None:
            if required_attr not in element.attrib:
                element.set(required_attr, "AUTO_ADDED")
                print(f"Added attribute '{required_attr}' to <{etree.QName(element.tag).localname}>")
                return True
            else:
                print(f"Attribute '{required_attr}' already exists on <{target_tag}>")
                return False
        else:
            print(f"Could not locate <{target_tag}> element to add attribute.")
            return False
    except Exception as e:
        print(f"Exception in add_missing_attribute: {e}")
        return False

def replace_invalid_tag_from_expected_list(tree, root, line, column, match):
    actual_tag = match.group(1)
    expected_raw = match.group(2)
    expected_tags = []
    # Extract only tag names from namespace-qualified entries
    for part in expected_raw.split(","):
        part = part.strip()
        if ":" in part:
            tag_name = part.split(":")[-1].replace("}", "").replace('"', '').strip()
            expected_tags.append(tag_name)
    if not expected_tags:
        print(f"No valid replacement tags found in match: {expected_raw}")
        return False
    new_tag = expected_tags[0]  # Use the first suggested tag
    elem = find_element_near_line(root, actual_tag, line)
    if elem is not None and elem.tag.endswith(actual_tag):
        print(f"Replacing <{actual_tag}> with <{new_tag}> at line {line}")
        elem.tag = new_tag
        return True
    print(f"Could not find <{actual_tag}> near line {line}")
    return False

def fix_invalid_value(tree, root, line, column, match):
    tag = match.group(1)
    elem = find_element_near_line(root, tag, line)
    if elem is not None:
        elem.text = "1"
        return True
    return False

def fix_empty_with_length(tree, root, line, column, match):
    expected_length = int(match.group(1))
    found = False
    print(f"Searching for element near line {line} with invalid length ≠ {expected_length} or 'MISSING_VALUE'")
    for elem in root.iter():
        if hasattr(elem, 'sourceline'):
            elem_line = elem.sourceline
            text = (elem.text or "").strip()
            if elem_line and abs(elem_line - int(line)) <= 5:
                print(f"Found <{elem.tag}> = '{text}' at line {elem_line}")
                if text == "MISSING_VALUE" or len(text) != expected_length:
                    elem.text = "X" * expected_length
                    print(f"Updated <{elem.tag}> to '{elem.text}' at line {elem_line}")
                    return True
    print(f"Could not fix element near line {line}")
    return False

def fix_invalid_placeholder(tree, error, valid_value="VALID"):
    tag_match = re.search(r"Element '(\w+)'", error['message'])
    value_match = re.search(r"Value '(.+?)'", error['message'])
    if tag_match and value_match:
        tag = tag_match.group(1)
        old_value = value_match.group(1)
        element = find_element_near_line(tree.getroot(), tag, error['line'])
        if element is not None:
            print(f"Replacing invalid value '{old_value}' in <{tag}> at line {error['line']}")
            element.text = valid_value
            return True
        else:
            print(f"Could not find <{tag}> near line {error['line']}")
    return False

def fix_invalid_value_length(tree, root, line, column, match, tag_rules=None):
    expected_length = int(match.group(1))
    tag_rules = tag_rules or {}
    print(f"Fixing invalid length at line {line}, expected: {expected_length}")
    for elem in root.iter():
        if hasattr(elem, 'sourceline') and elem.sourceline:
            eline = elem.sourceline
            if abs(eline - int(line)) <= 3:
                current_text = (elem.text or "").strip()
                tag = elem.tag
                if len(current_text) != expected_length:
                    if tag in tag_rules:
                        replacement = tag_rules[tag]
                        print(f"Using default from tag_rules: {replacement}")
                    else:
                        replacement = current_text[:expected_length].ljust(expected_length, "_")
                        print(f"Trimming/padding '{current_text}' to '{replacement}'")
                    elem.text = replacement
                    print(f"Fixed <{tag}> at line {eline} with value '{replacement}'")
                    return True
    print(f"Could not fix value near line {line}")
    return False

def add_missing_element(tree, root, line, column, match, message=None):
    try:
        if match and match.lastindex and match.lastindex >= 1:
            tag = match.group(1)
        elif message:
            # fallback if match fails: extract from message
            fallback_match = re.search(r"Element '(\w+)' is missing required element\(s\)", message)
            if fallback_match:
                tag = fallback_match.group(1)
            else:
                print(f"Could not extract tag from message: {message}")
                return False
        else:
            print("match and message are both missing.")
            return False
        parent = find_element_near_line(root, tag, line)
        if parent is not None:
            # Use the parent's namespace safely
            ns_uri = list(parent.nsmap.values())[0] if parent.nsmap else ""
            new_elem = etree.Element(f"{{{ns_uri}}}KitComponent" if ns_uri else "KitComponent")
            parent.append(new_elem)
            print(f"Inserted <KitComponent> into <{tag}> at line {line}")
            return True
        else:
            print(f"Could not find element <{tag}> near line {line}")
            return False

    except Exception as e:
        print(f"Error in add_missing_element: {e}")
        return False

def fix_value_with_expected_length(tree, root, line, column, match):
    expected_length = int(match.group(1))
    type_name = match.group(2)
    possible_tag = re.sub(r'Type$', '', type_name)
    tag = re.sub(r'^#AnonType_', '', possible_tag)
    elem = find_element_near_line(root, tag, line)
    if elem is not None:
        elem.text = "X" * expected_length  # Replace with dummy text of correct length
        print(f"Fixed <{tag}> at line {line} with length-{expected_length} value.")
        return True
    else:
        print(f"Could not find <{tag}> near line {line}")
        return False

def fix_invalid_placeholder_value(tree, root, line, column, match):
    print(f"Attempting to fix placeholder value at line {line}")
    for elem in root.iter():
        if elem.sourceline == line and elem.text and 'MISSING_VALUE' in elem.text:
            tag = elem.tag
            valid_options = VALID_VALUES.get(tag)
            if valid_options:
                print(f"Found valid options for <{tag}>: {valid_options}")
                elem.text = valid_options[0]  # Choose first valid value
                return True
            else:
                print(f"No valid values known for <{tag}>. Replacing with 'REVIEW_REQUIRED'")
                elem.text = 'REVIEW_REQUIRED'
                return True
    print(f"Could not find placeholder at line {line}")
    return False

def fix_value_not_matching_pattern(tree, root, line, column, match):
    invalid_value = match.group(1)
    regex_pattern = match.group(2)
    type_name = match.group(3)
    print(
        f"Attempting to fix value '{invalid_value}' at line {line} using pattern '{regex_pattern}' for type '{type_name}'")
    try:
        generated_value = rstr.xeger(regex_pattern)
    except Exception as e:
        print(f"Failed to generate a valid string from pattern '{regex_pattern}': {e}")
        return False
    for elem in root.iter():
        if hasattr(elem, 'sourceline') and elem.sourceline:
            eline = elem.sourceline
            if abs(eline - int(line)) <= 2:
                current_text = (elem.text or "").strip()
                if current_text == invalid_value:
                    elem.text = generated_value
                    print(
                        f"Replaced value at line {eline} with '{generated_value}' to match pattern '{regex_pattern}'")
                    return True
    print(f"Could not find element with value '{invalid_value}' near line {line}")
    return False

def fix_invalid_pattern(tree, root, line, column, match):
    """
    Fixes values that do not match a specific regex pattern.
    Replaces the value with a generated placeholder that matches the pattern.
    """
    invalid_value = match.group(1)
    pattern_str = match.group(2)
    type_name = match.group(3)
    print(
        f"Attempting to fix value '{invalid_value}' at line {line} using pattern '{pattern_str}' for type '{type_name}'")
    try:
        placeholder = rstr.xeger(pattern_str)
    except Exception as e:
        print(f"Could not generate placeholder for pattern '{pattern_str}': {e}")
        return False
    for elem in root.iter():
        if hasattr(elem, 'sourceline') and elem.sourceline:
            eline = elem.sourceline
            if abs(eline - int(line)) <= 2:
                if (elem.text or "").strip() == invalid_value:
                    print(f"Replacing invalid value in <{elem.tag}> at line {eline} with '{placeholder}'")
                    elem.text = placeholder
                    return True
    print(f"Could not find element with value '{invalid_value}' near line {line}")
    return False

def fix_element_only_content_and_value(tree, root, line, column, match):
    tag = match.group(1)
    elem = find_element_near_line(root, tag, line, column)
    if elem is not None:
        if list(elem):
            print(f"Removing children from <{tag}> at line {line}")
            for child in list(elem):
                elem.remove(child)
        else:
            print(f"No children to remove from <{tag}> at line {line}")
        print(f"Setting <{tag}> text to 'MISSING_VALUE'")
        elem.text = "MISSING_VALUE"
        return True
    else:
        print(f"Could not find <{tag}> near line {line}")
    return False

def add_missing_attribute_to_element(tree, root, line, column, match):
    attr = match.group(1)
    tag = match.group(2)
    elem = find_element_near_line(root, tag, line, column)
    if elem is not None:
        elem.set(attr, "MISSING_VALUE")
        print(f"Added missing attribute '{attr}' to <{tag}> at line {line}")
        return True
    return False

def add_expected_children(tree, root, line, column, match):
    parent_tag = match.group(1)
    raw_expected = match.group(2)
    # Handle namespace-style expected tag(s)
    # Ex: '"http://www.autocare.org":KitComponent' => ('http://www.autocare.org', 'KitComponent')
    expected_tags = []
    namespace_pattern = r'"([^"]+)":(\w+)'
    simple_pattern = r'(\w+)'  # fallback
    for part in raw_expected.split(','):
        part = part.strip()
        ns_match = re.match(namespace_pattern, part)
        if ns_match:
            ns_uri, tag = ns_match.groups()
            expected_tags.append((ns_uri, tag))
        else:
            simple_match = re.match(simple_pattern, part)
            if simple_match:
                tag = simple_match.group(1)
                expected_tags.append((None, tag))
    # Find parent
    parent_elem = find_element_near_line_namespace_sensitive(root, parent_tag, line)
    if parent_elem is None:
        parent_elem = find_element_by_localname(root, parent_tag)
    if parent_elem is not None:
        print(f"Adding expected children {expected_tags} to <{etree.QName(parent_elem.tag).localname}>")
        if parent_elem.text is None or not parent_elem.text.strip():
            parent_elem.text = "\n      "
        for ns_uri, tag in expected_tags:
            if ns_uri:
                child = etree.SubElement(parent_elem, f"{{{ns_uri}}}{tag}")
            else:
                child = etree.SubElement(parent_elem, tag)
            child.text = "MISSING_VALUE"
        return True
    else:
        print(f"Could not find <{parent_tag}> near line {line}")
        return False

def reorder_elements(tree, root, line, column, match):
    current_tag = match.group(1)  # e.g., 'Price'
    expected_tag = match.group(2)  # e.g., 'PriceSheetNumber'
    print(f"Attempting to reorder <{expected_tag}> before <{current_tag}> at line {line}")
    for parent in root.iter():
        children = list(parent)
        child_tags = [etree.QName(child.tag).localname for child in children]
        # Check both tags are in this parent
        if current_tag in child_tags and expected_tag in child_tags:
            current_index = child_tags.index(current_tag)
            expected_index = child_tags.index(expected_tag)
            # Fix only if expected_tag is after current_tag (i.e., wrong order)
            if expected_index > current_index:
                # Extract the actual child elements
                current_elem = children[current_index]
                expected_elem = children[expected_index]
                # Move expected_elem before current_elem
                parent.remove(expected_elem)
                parent.insert(current_index, expected_elem)
                print(f"Reordered <{expected_tag}> before <{current_tag}>")
                return True
    print(f"Could not find both <{expected_tag}> and <{current_tag}> in the same parent")
    return False

def insert_missing_element_before(tree, root, line, column, match):
    current_tag = match.group(1)
    expected_tag = match.group(2)
    for parent in root.iter():
        children = list(parent)
        tags = [etree.QName(child.tag).localname for child in children]
        if current_tag in tags and expected_tag not in tags:
            current_index = tags.index(current_tag)
            # Create the new element with namespace (autocare.org)
            ns = "http://www.autocare.org"
            new_elem = etree.Element(f"{{{ns}}}{expected_tag}")
            new_elem.text = "MISSING_VALUE"
            parent.insert(current_index, new_elem)
            print(f"Inserted missing <{expected_tag}> before <{current_tag}> at line {line}")
            return True
    print(f"Could not insert <{expected_tag}> near line {line}")
    return False

def fix_invalid_attribute_value(tree, root, line, column, match):
    attr_name = match.group(1)
    tag = match.group(2)
    elem = find_element_near_line(root, tag, line)
    if elem is not None:
        elem.attrib[attr_name] = "DEFAULT"
        return True
    return False

def fix_min_length_violation(tree, root, line, column, match):
    element = find_element_near_line(root, None, line)
    if element is not None:
        text = (element.text or "").strip()  # Safely handle None
        min_len_match = re.search(r"minLength '(\d+)'", match.string)
        if min_len_match:
            min_len = int(min_len_match.group(1))
            if len(text) < min_len:
                element.text = text.ljust(min_len, "_")  # Pad with underscores
                return True
    return

def fix_min_inclusive_violation(tree, root, line, column, match):
    element = find_element_near_line(root, None, line)
    if element is not None:
        try:
            value = int((element.text or "0").strip())
            min_val_match = re.search(r"minInclusive '(\d+)'", match.string)
            if min_val_match:
                min_val = int(min_val_match.group(1))
                if value < min_val:
                    element.text = str(min_val)
                    return True
        except ValueError:
            pass
    return False

def fix_missing_child_element(elem, *args):
    if len(args) < 1:
        return False
    child_tag = args[-1]
    namespace = "http://www.autocare.org"
    new_elem = etree.Element(QName(namespace, child_tag))
    new_elem.text = "MISSING_VALUE"
    elem.append(new_elem)
    print(f"Added missing child <{child_tag}> to <{elem.tag}>")
    return True

def remove_disallowed_attributes(tree, root, line, column, match, message):
    """
    Remove all attributes from the matched tag if the message says they're disallowed.
    """
    try:
        # Attempt to find the tag from match or infer it from message
        tag = match.group(1) if match and match.groups() else None
        if not tag:
            print(f"No tag found in error message: {message}")
            return False
        # Find the element near the given line
        elem = find_element_near_line(root, tag, line)
        if elem is None:
            print(f"Could not find <{tag}> near line {line} to remove disallowed attributes.")
            return False
        print(f"Removing disallowed attributes from <{tag}> at line {line}")
        # Remove all attributes (or enhance to remove only specific ones)
        elem.attrib.clear()
        return True
    except Exception as e:
        print(f"Exception in remove_disallowed_attributes for <{tag}> at line {line}: {e}")
        return False

def fix_invalid_enum(root, error):
    value = error.get("value")
    enum_values = error.get("enum")
    line = error.get("line")
    if not value or not enum_values or not line:
        print("Missing data in error for fix_invalid_enum")
        return
    enum_list = [v.strip() for v in enum_values.split(',') if v.strip()]
    if not enum_list:
        print("No valid enumeration values found.")
        return
    replacement_value = enum_list[0]
    for elem in root.iter():
        if elem.sourceline is None:
            continue
        if abs(elem.sourceline - int(line)) > 2:
            continue
        if elem.text and value in elem.text:
            print(f"Replacing invalid enum value '{value}' with '{replacement_value}' in element <{elem.tag}> at line {elem.sourceline}")
            elem.text = replacement_value
            return
        for attr in elem.attrib:
            if elem.attrib[attr] == value:
                print(f"Replacing invalid enum attribute value '{value}' with '{replacement_value}' in <{elem.tag} {attr}> at line {elem.sourceline}")
                elem.attrib[attr] = replacement_value
                return
    print(f"Could not find value '{value}' near line {line} to replace with valid enum.")

def remove_invalid_attribute(tree, root, line, column, match):
    tag = match.group(1)
    attr = match.group(2)
    found = False
    for elem in root.iter():
        elem_tag = elem.tag.split("}")[-1]  # remove namespace if any
        elem_line = getattr(elem, 'sourceline', -1)
        if elem_tag == tag and attr in elem.attrib:
            print(f"Found <{tag}> at line {elem_line} with attribute '{attr}': {elem.attrib}")
            del elem.attrib[attr]
            found = True
    if not found:
        print(f"No <{tag}> found with attribute '{attr}' to remove")
    return found

def replace_invalid_enum_value(tree, root, line, column, match, message):
    invalid_value = match.group(1)
    enum_list_raw = match.group(2)
    # Clean and split enum values
    valid_values = [v.strip() for v in enum_list_raw.split(",") if v.strip()]
    if not valid_values:
        print("Could not parse valid enumeration values.")
        return False
    for elem in root.iter():
        if elem.sourceline == line and (elem.text or "").strip() == invalid_value:
            print(f"Replacing invalid value '{invalid_value}' in <{elem.tag}> with '{valid_values[0]}'")
            elem.text = valid_values[0]
            return True
    print(f"Could not find element with value '{invalid_value}' at line {line}")
    return False

def replace_with_enumeration_value(tree, root, line, column, match):
    valid_values = match.group(1).split(', ')
    for elem in root.iter():
        if hasattr(elem, 'sourceline') and elem.sourceline == line:
            if elem.text.strip() == "MISSING_VALUE":
                elem.text = valid_values[0]  # pick first valid enum
                print(f"Replaced 'MISSING_VALUE' with '{valid_values[0]}' in <{elem.tag}> at line {line}")
                return True
    print(f"Could not fix MISSING_VALUE at line {line}")
    return False

def fix_prolog_content_error(xml_path):
    with open(xml_path, 'rb') as f:
        content = f.read()
    # Remove BOM if present
    if content.startswith(b'\xef\xbb\xbf'):
        content = content[3:]
    # Decode to string
    text = content.decode('utf-8', errors='ignore')
    # Find first XML start tag
    first_tag_index = text.find('<')
    if first_tag_index != -1:
        cleaned_text = text[first_tag_index:]
    else:
        cleaned_text = text  # fallback
    output_path = "corrected_output/fixed.xml"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(cleaned_text)
    print("Cleaned prolog content in XML file and saved to corrected_output/fixed.xml.")

def fix_max_length_violation(tree, root, line, column, match, full_message=None):
    try:
        actual_value = match.group(1)
        actual_length = int(match.group(2))
        max_length = int(match.group(3))
        if actual_length <= max_length:
            print("Value already within allowed maxLength.")
            return False
        print(f"🔧 Trimming value '{actual_value}' (len={actual_length}) to maxLength={max_length}")
        # Find the element near the line
        element = find_element_near_line(root, None, line)
        if element is None:
            print(f"Could not find element near line {line}")
            return False
        trimmed_value = actual_value[:max_length]
        element.text = trimmed_value
        print(f"Trimmed <{etree.QName(element.tag).localname}> at line {line} to '{trimmed_value}'")
        return True
    except Exception as e:
        print(f"Exception in fix_max_length_violation: {e}")
        return False

def add_element_with_attribute_if_missing(tree, root, line, column, match, full_message=None):
    required_attr = match.group(1)
    target_tag = match.group(2)
    print(f"Attempting to create <{target_tag}> with missing attribute '{required_attr}'")
    # Check if element exists anywhere first
    existing = find_element_by_localname(root, target_tag)
    if existing:
        print(f"<{target_tag}> already exists, skipping creation.")
        return False
    # If missing, add it under root (or guess likely parent if possible)
    new_elem = etree.SubElement(root, target_tag)
    new_elem.set(required_attr, "AUTO_ADDED")
    new_elem.text = "MISSING_VALUE"
    print(f"Created <{target_tag}> with attribute '{required_attr}' and text 'MISSING_VALUE'")
    return True

def fix_min_length_text(elem, min_length=1, placeholder="PLACEHOLDER"):
    """Ensures the text content of an element meets the minimum length."""
    if elem is not None and (elem.text is None or len(elem.text.strip()) < min_length):
        elem.text = placeholder[:min_length]
        print(f"✅ Fixed short or empty content in <{elem.tag}>: '{elem.text}'")

def add_required_attribute_to_element(tree, error):
    """
    Fix for: Attribute '<attr>' must appear on element '<element>'
    Adds the missing attribute to the specified element if it's not already present.
    """
    try:
        pattern = r"Attribute '(\w+)' must appear on element '(\w+)'"
        match = re.search(pattern, error['message'])
        if not match:
            return False

        attr, tag = match.groups()

        print(f"🔧 Applying: add_required_attribute_to_element on <{tag}> to add @{attr} at line {error['line']}")
        found = False
        for elem in tree.iter(tag):
            elem_line = elem.sourceline
            if abs(elem_line - int(error["line"])) <= 2:  # near the error line
                if attr not in elem.attrib:
                    elem.attrib[attr] = "MISSING_VALUE"
                    found = True
        if not found:
            print(f"⚠️ Could not find <{tag}> near line {error['line']}")
        return found
    except Exception as e:
        print(f"❌ Exception in add_required_attribute_to_element: {e}")
        return False
