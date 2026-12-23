"""Verify finalized SPL transfers only. This does not attest revenue funding."""
from .holders_identity import SOLANA, token_address

GENESIS = '5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d'
TOKEN_PROGRAM = 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'
TOKEN_2022_PROGRAM = 'TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'
TOKEN_PROGRAMS = {TOKEN_PROGRAM, TOKEN_2022_PROGRAM}


def verified_transfers(rpc, signature, mint, owner):
    token_address(SOLANA, mint)
    token_address(SOLANA, owner)
    if rpc('getGenesisHash', []) != GENESIS:
        raise ValueError('Wrong Solana network')
    statuses = rpc('getSignatureStatuses', [[signature], {'searchTransactionHistory':True}])
    status = statuses['value'][0]
    if not status or status.get('confirmationStatus') != 'finalized' or status.get('err') is not None:
        return []
    tx = rpc('getTransaction', [signature, {'encoding':'jsonParsed', 'commitment':'finalized', 'maxSupportedTransactionVersion':0}])
    if (not tx or tx['meta'].get('err') is not None or tx['slot'] != status['slot']
            or tx['transaction']['signatures'][0] != signature):
        return []
    if not (tx.get('version') == 'legacy' or type(tx.get('version')) is int and tx['version'] == 0):
        raise ValueError('Unsupported Solana transaction version; requires reviewed parser')
    message = tx['transaction']['message']
    balances = {message['accountKeys'][b['accountIndex']]['pubkey']: b
                for b in tx['meta']['postTokenBalances']
                if b.get('mint') == mint and b.get('owner') == owner and b.get('programId') in TOKEN_PROGRAMS}
    instructions = list(message['instructions'])
    for group in tx['meta'].get('innerInstructions', []):
        instructions.extend(group['instructions'])
    result=[]
    for index, instruction in enumerate(instructions):
        parsed=instruction.get('parsed', {})
        info=parsed.get('info', {})
        if (instruction.get('programId') not in TOKEN_PROGRAMS or parsed.get('type') != 'transferChecked'
                or info.get('mint') != mint or info.get('destination') not in balances):
            continue
        destination = balances[info['destination']]
        amount=info.get('tokenAmount', {})
        if (destination['programId'] != instruction['programId']
                or not isinstance(amount.get('amount'), str) or not amount['amount'].isdigit()
                or int(amount['amount']) <= 0 or type(amount.get('decimals')) is not int
                or not 0 <= amount['decimals'] <= 255
                or amount['decimals'] != destination.get('uiTokenAmount', {}).get('decimals')):
            continue
        result.append({'signature':signature,'slot':tx['slot'],'instruction_index':index,'mint':mint,
                       'destination_owner':owner,'source_account':info.get('source'),
                       'authority':info.get('authority'),'amount_raw':amount['amount'],
                       'decimals':amount['decimals'],'token_program':instruction['programId'],
                       'amount_scope':'instruction_gross_amount_not_net_receipt',
                       'status':'finalized_transfer_only',
                       'revenue_funding_verified':False,'notification_eligible':False})
    return result


def collector_swap(rpc, signature, collector, input_mint, output_mint):
    """Bounded execution evidence, not proof of every input's revenue provenance."""
    incoming = verified_transfers(rpc, signature, output_mint, collector)
    if not incoming:
        return None
    tx = rpc('getTransaction', [signature, {'encoding':'jsonParsed', 'commitment':'finalized', 'maxSupportedTransactionVersion':0}])
    if (not tx or tx['meta'].get('err') is not None or tx['slot'] != incoming[0]['slot']
            or tx['transaction']['signatures'][0] != signature):
        return None
    keys = tx['transaction']['message']['accountKeys']
    if not any(k['pubkey'] == collector and k.get('signer') is True for k in keys):
        return None
    def balance(side, mint):
        entries=[b for b in tx['meta'][side] if b.get('owner') == collector and b.get('mint') == mint
                 and b.get('programId') in TOKEN_PROGRAMS]
        # Missing is unknown, not zero. Newly created accounts require separate review.
        if not entries:
            raise ValueError('Missing collector token balance')
        return sum(int(b['uiTokenAmount']['amount']) for b in entries)
    spent=balance('preTokenBalances',input_mint)-balance('postTokenBalances',input_mint)
    received=balance('postTokenBalances',output_mint)-balance('preTokenBalances',output_mint)
    if spent <= 0 or received <= 0 or received != sum(int(t['amount_raw']) for t in incoming):
        return None
    return {'status':'finalized_collector_swap','signature':signature,'slot':tx['slot'],
            'collector':collector,'input_mint':input_mint,'input_spent_raw':str(spent),
            'output_mint':output_mint,'output_received_raw':str(received),
            'revenue_funding_verified':False,'burn_verified':False,'distribution_verified':False,
            'limitation':'Collector ownership must be reviewed against official docs. Full provenance of spent funds not traced.',
            'notification_eligible':False}
