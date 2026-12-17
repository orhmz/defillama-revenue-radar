"""Persist exact-token discovery work separately from protocol ownership reviews."""
import copy
from datetime import datetime, timedelta
from .holders_research_http import digest
from .holders_identity import token_address

POLICY = 'exact-contract-provider-hints-v2'


def key_for(found, policy=None):
    policy = POLICY if policy is None else policy
    if not isinstance(found, dict) or 'chain_id' not in found:
        raise ValueError('Invalid discovery identity')
    address = token_address(found['chain_id'], found.get('address'))
    if address != found.get('address'):
        raise ValueError('Noncanonical discovery identity')
    return digest([policy, found['chain_id'], address])


def validate_items(items):
    if not isinstance(items, dict):
        raise ValueError('Invalid token discovery archive')
    for key, item in items.items():
        if (not isinstance(item, dict) or not isinstance(item.get('policy'), str)
                or not 1 <= len(item['policy']) <= 128
                or key_for(item.get('identity'), item['policy']) != key
                or not isinstance(item.get('discovery'), dict)
                or not isinstance(item.get('seed_protocol_ids'), list)):
            raise ValueError('Invalid token discovery identity')
        TokenQueue.validate(item['discovery'])


class TokenQueue:
    def __init__(self, previous, now, budget=8):
        self.now, self.budget, self.jobs = now, budget, 0
        self.items = copy.deepcopy(previous.get('token_discovery', {}))
        self.seen = set()
        validate_items(self.items)
        if 'token_discovery' in previous:
            return
        # Upgrade old per-protocol work without resetting attempts. Provider
        # hints are token evidence only, never shared ownership approvals.
        for ident, row in previous.get('protocols', {}).items():
            found, discovery = row.get('candidate'), row.get('discovery')
            if not found or not found.get('supported') or not discovery or discovery.get('attempt_accounting_version') != 2:
                continue
            self.validate(discovery)
            key = key_for(found)
            if key not in self.items:
                self.items[key] = {'policy':POLICY, 'identity':self.identity(found),
                                  'discovery':copy.deepcopy(discovery), 'seed_protocol_ids':[]}
            item = self.items[key]
            if ident not in item['seed_protocol_ids']:
                item['seed_protocol_ids'].append(ident)
            # The maximum is conservative; summing would count prior shared
            # cached observations as distinct network attempts.
            if discovery['attempts'] > item['discovery']['attempts']:
                item['discovery'] = copy.deepcopy(discovery)

    @staticmethod
    def identity(found):
        return {k:found[k] for k in ('chain_id','address')}

    @staticmethod
    def validate(record):
        if type(record.get('attempts')) is not int or not 0 <= record['attempts'] <= 2:
            raise ValueError('Invalid token discovery attempts')
        if record.get('official_binding_verified', False) is not False:
            raise ValueError('Discovery cannot approve protocol ownership')
        due = record.get('retry_after')
        if due and datetime.fromisoformat(due).tzinfo is None:
            raise ValueError('Naive discovery checkpoint')

    def lookup(self, found, discover):
        key = key_for(found)
        item = self.items.setdefault(key, {'policy':POLICY,'identity':self.identity(found),
            'seed_protocol_ids':[],'discovery':{'attempts':0,'attempt_accounting_version':2}})
        old = item['discovery']
        due = old.get('status') != 'unsupported_provider_network' and (
            not old.get('retry_after') or self.now >= datetime.fromisoformat(old['retry_after']))
        if key not in self.seen and self.jobs < self.budget and old['attempts'] < 2 and due:
            self.seen.add(key)
            result = discover(found)
            if type(result.get('attempted')) is not bool or result.get('official_binding_verified') is not False:
                raise ValueError('Invalid discovery result')
            attempted = result['attempted']
            item['discovery'] = {**result,'attempts':old['attempts'] + int(attempted),
                'attempt_accounting_version':2,
                'attempted_at':self.now.isoformat() if attempted else old.get('attempted_at'),
                'retry_after':(self.now + (timedelta(days=1) if attempted or result.get('evidence') else timedelta(hours=1))).isoformat(),
                'resume_condition':'maximum_two_attempts_per_exact_token; reviewed_policy_or_token_change_required'}
            self.jobs += 1
        return copy.deepcopy(item['discovery']), key
