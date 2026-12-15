"""Select reviewed issuer rules by stable parent ID and exact HTTPS hostname."""
from urllib.parse import urlsplit


def index_rules(rules):
    by_id, families = {}, []
    for rule in rules:
        for ident in rule.get('protocol_ids', []):
            if ident in by_id:
                raise ValueError('Ambiguous official binding')
            by_id[ident] = rule
        family = rule.get('protocol_family')
        if family:
            if (not isinstance(family.get('parent_id'), str) or not family['parent_id'].startswith('parent#')
                    or not isinstance(family.get('hosts'), list) or not family['hosts']
                    or any(not isinstance(h,str) or '/' in h or h.lower()!=h for h in family['hosts'])):
                raise ValueError('Invalid reviewed protocol family')
            families.append(rule)
    return by_id, families


def select_rule(ident, metadata, indexed):
    by_id, families = indexed
    matches = [by_id[ident]] if ident in by_id else []
    try:
        url = urlsplit(metadata.get('url') or '')
        safe = url.scheme == 'https' and not url.username and not url.password and url.port in (None,443)
    except ValueError:
        url, safe = None, False
    if safe:
        for rule in families:
            family = rule['protocol_family']
            if metadata.get('parentProtocol') == family['parent_id'] and url.hostname in family['hosts']:
                if all(rule is not r for r in matches):matches.append(rule)
    if len(matches) > 1:
        raise ValueError('Ambiguous explicit/family official binding')
    if not matches:return None,None
    return matches[0], 'explicit_protocol_id' if ident in by_id else 'reviewed_parent_and_exact_domain'
