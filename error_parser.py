import re

def parse_error_file(error_file_path):
    parsed_errors = []

    with open(error_file_path, 'r', encoding='utf-8') as file:
        for line in file:
            line = line.strip()
            if not line:
                continue

            # Case 1: Validation errors
            validation_match = re.search(r'Validation\s+(\d+),\s*(\d+)\s+(.*)', line)
            if validation_match:
                parsed_errors.append({
                    'line': int(validation_match.group(1)),
                    'column': int(validation_match.group(2)),
                    'message': validation_match.group(3).strip(),
                    'type': 'validation'
                })

            # Case 2: Well Formed errors (e.g., Content is not allowed in prolog)
            elif line.startswith("Well Formed"):
                wf_match = re.search(r'Well Formed\s+(\d+),\s*(\d+)\s+(.*)', line)
                if wf_match:
                    parsed_errors.append({
                        'line': int(wf_match.group(1)),
                        'column': int(wf_match.group(2)),
                        'message': wf_match.group(3).strip(),
                        'type': 'well_formed'
                    })

    return parsed_errors

def parse_corefiling_errors(error_text):
    """
    Parses CoreFiling error messages and returns a list of dicts with keys:
    'line', 'column', 'message'.
    """
    errors = []
    # Example error line format:
    # Validation 11, 52 cvc-length-valid: Value 'MISSING_VALUE' ...

    pattern = re.compile(
        r"Validation\s+(\d+),\s*(\d+)\s+(.*)"
    )

    for line in error_text.splitlines():
        match = pattern.match(line)
        if match:
            line_num = int(match.group(1))
            col_num = int(match.group(2))
            message = match.group(3).strip()
            errors.append({
                "line": line_num,
                "column": col_num,
                "message": message
            })
    return errors