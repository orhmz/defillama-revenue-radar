"""Pin identity fields in a reviewed official API without pinning live prices."""
import json


def project_json(raw, selection):
    data = json.loads(raw)
    for key in selection.get('path', []):
        if not isinstance(data, dict) or key not in data:
            raise ValueError('Official JSON schema changed')
        data = data[key]
    match = selection.get('match')
    if match is not None:
        if not isinstance(data, list):
            raise ValueError('Official JSON collection changed')
        rows = [r for r in data if isinstance(r, dict) and all(
            key in r and type(r[key]) is type(value) and r[key] == value for key, value in match.items())]
        if len(rows) != 1:
            raise ValueError('Official JSON identity missing or ambiguous')
        data = rows[0]
    expected = selection['expected']
    if not isinstance(data, dict) or any(key not in data or type(data[key]) is not type(value)
                                        or data[key] != value for key, value in expected.items()):
        raise ValueError('Official JSON identity fields changed')
    return {key: data[key] for key in expected}
