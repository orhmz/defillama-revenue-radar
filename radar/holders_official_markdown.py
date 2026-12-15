"""Pin an entire reviewed Markdown section; ignore only publisher boilerplate."""


def project_markdown(raw, selection):
    heading = selection['heading']
    if not isinstance(heading, str) or not heading.startswith('# '):
        raise ValueError('Only reviewed top-level Markdown sections are supported')
    lines = raw.splitlines()
    starts, fenced = [], False
    for i, line in enumerate(lines):
        if line.lstrip().startswith(('```', '~~~')):
            fenced = not fenced
        if line == heading and not fenced:
            starts.append(i)
    if len(starts) != 1:
        raise ValueError('Official Markdown section missing or ambiguous')
    start = starts[0]
    end = len(lines)
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if line.startswith('# ') or line.strip() == '---':
            end = i
            break
        if line.lstrip().startswith(('```', '~~~')):
            raise ValueError('Code block is not an official token statement')
    # Pin the complete body, including any added migration/security warning.
    # Only line-ending representation and outer blank lines are normalized.
    return {'heading': heading, 'body': '\n'.join(lines[start + 1:end]).strip()}
