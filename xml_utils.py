def find_element_near_line(root, tag=None, line=None, max_offset=10):
    best_match = None
    min_distance = float('inf')

    for elem in root.iter():
        if elem.sourceline is None:
            continue

        elem_line = elem.sourceline
        local_tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag

        if tag and local_tag != tag:
            continue

        distance = abs(elem_line - line)
        if distance < min_distance and distance <= max_offset:
            min_distance = distance
            best_match = elem

    return best_match