pattern_rule_map = [
    {
        "pattern": r"Invalid content was found starting with element '(\w+)'\. One of '\{\"(.+?)\":(\w+)\}' is expected\.",
        "action": "replace_invalid_element_with_namespaced_expected"
    },
    {
        "pattern": r"Invalid content was found starting with element '(\w+)'\. One of '\{(.+?)\}' is expected\.",
        "action": "replace_invalid_element_with_expected"
    },
    {
        "pattern": r"Element '(\w+)' cannot have character \[children\], because the type's content type is element-only",
        "action": "fix_element_only_content"
    },
    {
        "pattern": r"Element '(\w+)' is missing required attribute '(\w+)'",
        "action": "add_missing_attribute"
    },
    {
        "pattern": r"Element '(\w+)': The attribute '(\w+)' is required but missing\.",
        "action": "add_missing_attribute"
    },
    {
        "pattern": r"Element '(\w+)' is not valid.*One of '\{(.+?)\}' is expected",
        "action": "replace_invalid_tag_from_expected_list"
    },
    {
        "pattern": r"Invalid content was found starting with element '(\w+)'\. One of '\{(.+?)\}' is expected",
        "action": "replace_invalid_tag_from_expected_list"
    },
    {
        "pattern": r"The value '.*' of element '(\w+)' is not valid",
        "action": "fix_invalid_value"
    },
    {
        "pattern": r"Element '(\w+)' is not valid",
        "action": "fix_invalid_value"
    },
    {
        "pattern": r"Element '(\w+)' is invalid.*Value '(.+?)' is not facet-valid with respect to maxLength '(\d+)'",
        "action": "fix_empty_with_length"
    },
    {
        "pattern": r"Element '(\w+)' is invalid.*The value '(.+?)' is not accepted by the pattern.*",
        "action": "fix_invalid_placeholder"
    },
    {
        "pattern": r"cvc-length-valid: Value '.*?' with length = '\d+' is not facet-valid with respect to length '(\d+)' for type '(.*?)'\.",
        "action": "fix_invalid_value_length"
    },
    {
        "pattern": r"Element '(\w+)' is missing required element\(s\)",
        "action": "add_missing_element"
    },
    {
        "pattern": r"cvc-length-valid: Value 'MISSING_VALUE' with length = '\d+' is not facet-valid with respect to length '(\d+)' for type '.*?(\w+)'",
        "action": "fix_value_with_expected_length"
    },
    {
        "pattern": r"The value 'MISSING_VALUE' of element '(\w+)' is not valid",
        "action": "fix_invalid_placeholder_value"
    },
    {
        "pattern": r"cvc-pattern-valid: Value '(.+)' is not facet-valid with respect to pattern '(.*?)' for type '(.*?)'",
        "action": "fix_value_not_matching_pattern"
    },
    {
        "pattern": r"cvc-pattern-valid: Value '(.+)' is not facet-valid with respect to pattern '(.+)' for type '(\w+)'",
        "action": "fix_invalid_pattern"
    },
    {
        "pattern": r"Element '(\w+)' must have no element \[children\], and the value must be valid",
        "action": "fix_element_only_content_and_value"
    },
    {
        "pattern": r"Attribute '(\w+)' must appear on element '(\w+)'",
        "action": "add_missing_attribute_to_element"
    },
    {
        "pattern": r"The content of element '(\w+)' is not complete\. One of '\{(.+?)\}' is expected\.",
        "action": "add_expected_children"
    },
    {
        "pattern": r"Invalid content was found starting with element '(\w+)'. One of '\{.*?\}(\w+)' is expected",
        "action": "reorder_elements"
    },
    {
        "pattern": r"Invalid content was found starting with element '(\w+)'. One of '\{.*?\}(\w+)' is expected",
        "action": "insert_missing_element_before"
    },
    {
        "pattern": r"The value '.*?' of attribute '(\w+)' on element '(\w+)' is not valid",
        "action": "fix_invalid_attribute_value"
    },
    {
        "pattern": r"minLength-valid: Value '.*?' with length = '(\d+)' is not facet-valid.*?minLength '(\d+)'",
        "action": "fix_min_length_violation"
    },
    {
        "pattern": r"minInclusive-valid: Value '(\d+)' is not facet-valid with respect to minInclusive '(\d+)'",
        "action": "fix_min_inclusive_violation"
    },
    {
        "pattern": r"The content of element '(\w+)' is not complete\. One of .*?:(\w+)",
        "action": "fix_missing_child_element"
    },
    {
        "pattern": r"Attribute '(\w+)' is not allowed on element '(\w+)'",  # Adjust based on your error message
        "action": "remove_disallowed_attributes"
    },
    {
        "pattern": r"cvc-enumeration-valid: Value '(?P<value>[^']+)' is not facet-valid with respect to enumeration \[(?P<enum>[^]]+)\]\. It must be a value from the enumeration\.",
        "action": "fix_invalid_enum"
    },
    {
        "pattern": r"Element '(\w+)' is a simple type, so it cannot have attributes.*the attribute, '(\w+)' was found",
        "action": "remove_invalid_attribute"
    },
    {
        "pattern": r"cvc-enumeration-valid: Value '([^']+)' is not facet-valid with respect to enumeration '\[([^\]]+)\]'\.",
        "action": "replace_invalid_enum_value"
    },
    {
        "pattern": r"Value 'MISSING_VALUE' is not facet-valid with respect to enumeration '\[([^\]]+)'\]",
        "action": "replace_with_enumeration_value"
    },
    {
        "pattern": r"cvc-datatype-valid\.1\.2\.1: '.*?' is not a valid value for 'date'",
        "action": "fix_invalid_date_format"
    },
    {
        "pattern": "cvc-maxLength-valid: Value '(.*?)' with length = '(\\d+)' is not facet-valid with respect to maxLength '(\\d+)'",
        "action": "fix_max_length_violation"
    },
    {
        "pattern": "Attribute '(\\w+)' must appear on element '(\\w+)'",
        "action": "add_element_with_attribute_if_missing"
    },
    {
        "pattern": r"Value '' with length = '0' is not facet-valid.*minLength '1'",
        "action": "fix_min_length_text"
    },
    {
        "pattern": r"Attribute '(\w+)' must appear on element '(\w+)'",
        "action": "add_required_attribute_to_element"
    }
]
