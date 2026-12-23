"""Pin an entire reviewed Markdown section; ignore only publisher boilerplate."""
import hashlib


def project_markdown(raw, selection):
    heading = selection['heading']
    if not isinstance(heading, str) or not heading.startswith('# '):
        raise ValueError('Only reviewed top-level Markdown sections are supported')
    if selection.get('through_end') is True:
        # Reviewed complete document body, including code examples and all
        # trailing warnings/links. Code is literal data, never executed.
        lines = raw.splitlines()
        starts, fence = [], None
        for i, line in enumerate(lines):
            stripped = line.strip()
            if fence:
                if stripped and set(stripped) == {fence[0]} and len(stripped) >= fence[1]:
                    fence = None
                continue
            if stripped.startswith(('```', '~~~')):
                char = stripped[0]
                length = len(stripped) - len(stripped.lstrip(char))
                fence = (char, length)
                continue
            if line == heading:
                starts.append(i)
        if fence or len(starts) != 1:
            raise ValueError('Official Markdown body missing, ambiguous or unterminated')
        preamble = '\n'.join(lines[:starts[0]]).strip()
        if hashlib.sha256(preamble.encode()).hexdigest() not in selection.get('preamble_sha256', []):
            raise ValueError('Official Markdown preamble changed; review new version')
        return {'heading': heading, 'body': '\n'.join(lines[starts[0] + 1:]).strip()}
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
