"""Read reviewed literal declarations from one named Solidity library as data.

This is deliberately not a Solidity evaluator. Expressions, casts, ambiguous
names, malformed comments/strings and nonliteral declarations fail closed.
"""
import re


def project_solidity(raw, selection):
    # Comments and quoted strings must never masquerade as declarations.
    pattern = r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''
    clean = re.sub(pattern, ' ', raw)
    if any(x in clean for x in ('/*', '*/', '"', "'")):
        raise ValueError('Malformed Solidity comment/string')
    name = selection['library']
    if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', name):
        raise ValueError('Invalid reviewed library')
    starts = list(re.finditer(r'\blibrary\s+' + re.escape(name) + r'\s*\{', clean))
    if len(starts) != 1:
        raise ValueError('Official library missing or ambiguous')
    start, depth, end = starts[0].end(), 1, None
    for i in range(start, len(clean)):
        if clean[i] == '{': depth += 1
        elif clean[i] == '}': depth -= 1
        if depth == 0: end = i; break
    if end is None:
        raise ValueError('Unclosed official library')
    body = clean[start:end]
    # Selected declarations must be directly in the library, never a function.
    if '{' in body or '}' in body:
        raise ValueError('Nested code is outside reviewed literal-library scope')
    fields = {}
    for key, expected in selection['expected'].items():
        if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', key):
            raise ValueError('Invalid selected declaration')
        if len(re.findall(r'\b' + re.escape(key) + r'\b', body)) != 1:
            raise ValueError('Official constant missing or ambiguous')
        kind = 'address' if isinstance(expected, str) else 'uint8' if type(expected) is int else None
        value_pattern = r'0x[0-9a-fA-F]{40}' if kind == 'address' else r'[0-9]+'
        match = re.search(r'(?:^|;)\s*' + str(kind) + r'\s+internal\s+constant\s+' +
                          re.escape(key) + r'\s*=\s*(' + value_pattern + r')\s*;', body)
        if not kind or not match:
            raise ValueError('Official constant is not a reviewed literal declaration')
        value = match[1].lower() if kind == 'address' else int(match[1])
        if value != expected:
            raise ValueError('Official Solidity identity changed')
        fields[key] = value
    return {'library': name, 'fields': fields}
