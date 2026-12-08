"""Verify finalized SPL transfers only. This does not attest revenue funding."""
from .holders_identity import SOLANA, token_address

GENESIS = '5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d'
TOKEN_PROGRAM = 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'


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
    message = tx['transaction']['message']
    balances = {message['accountKeys'][b['accountIndex']]['pubkey']: b
                for b in tx['meta']['postTokenBalances']
                if b.get('mint') == mint and b.get('owner') == owner and b.get('programId') == TOKEN_PROGRAM}
    instructions = list(message['instructions'])
    for group in tx['meta'].get('innerInstructions', []):
        instructions.extend(group['instructions'])
    result=[]
    for index, instruction in enumerate(instructions):
        parsed=instruction.get('parsed', {})
        info=parsed.get('info', {})
        if (instruction.get('programId') != TOKEN_PROGRAM or parsed.get('type') != 'transferChecked'
                or info.get('mint') != mint or info.get('destination') not in balances):
            continue
        amount=info.get('tokenAmount', {})
        if not str(amount.get('amount', '')).isdigit() or int(amount['amount']) <= 0:
            continue
        result.append({'signature':signature,'slot':tx['slot'],'instruction_index':index,'mint':mint,
                       'destination_owner':owner,'source_account':info.get('source'),
                       'authority':info.get('authority'),'amount_raw':amount['amount'],
                       'decimals':amount['decimals'],'status':'finalized_transfer_only',
                       'revenue_funding_verified':False,'notification_eligible':False})
    return result
