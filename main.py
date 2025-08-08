import os
from fixer.xml_loader import load_xml
from fixer.error_parser import parse_error_file
from fixer.rule_engine import apply_rules, fix_prolog_content_error

def clean_prolog_if_needed(xml_path, error_list):
    for err in error_list:
        if "Content is not allowed in prolog" in err.get("message", ""):
            print("Prolog content error detected. Cleaning file...")
            fix_prolog_content_error(xml_path)
            print("Cleaned prolog content in XML file and saved to corrected_output/fixed.xml.")
            return "corrected_output/fixed.xml"
    return xml_path

def main():
    original_xml_path = "raw_data/sample.xml"
    error_path = "error_reports/corefiling_errors.txt"
    output_path = "corrected_output/fixed.xml"
    errors = parse_error_file(error_path)
    xml_path = clean_prolog_if_needed(original_xml_path, errors)
    print(f"Trying to open: {xml_path}")
    tree, root = load_xml(xml_path)
    print(f"XML loaded. Root: <{root.tag}>")
    filtered_errors = [e for e in errors if "Content is not allowed in prolog" not in e.get("message", "")]
    if not filtered_errors:
        print("No remaining validation errors found. Nothing to fix.")
        return
    print(f"🔧 Fixing {len(filtered_errors)} error(s)...")
    total_errors = len(filtered_errors)
    fixed_count = apply_rules(tree, root, filtered_errors)
    if fixed_count > 0:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        tree.write(output_path, pretty_print=True, encoding='utf-8', xml_declaration=True)
        print(f"Fixed XML saved to: {output_path}")
        print(f"Successfully fixed {fixed_count} out of {total_errors} error(s).")
    else:
        print("No changes were made.")

if __name__ == "__main__":
    main()
