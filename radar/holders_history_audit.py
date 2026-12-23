"""Archive GitHub publications without claiming ChatGPT delivery or metric equivalence."""
import hashlib
import re


def audit(issues):
    publications={}
    for issue in issues:
        if ('pull_request' in issue or issue.get('user',{}).get('login')!='github-actions[bot]'
                or not issue.get('title','').startswith('Revenue radar:')):
            continue
        body=issue.get('body') or ''
        markers=re.findall(r'^radar-event:(.+)$',body,re.M)
        metric=re.search(r'^Source: https://api\.llama\.fi/overview/fees\?dataType=(\w+)\s*$',body,re.M)
        publications[str(issue['number'])]={'source':issue['html_url'],'created_at':issue['created_at'],
            'body_sha256':hashlib.sha256(body.encode()).hexdigest(),'metric':metric.group(1) if metric else None,
            'event_markers':sorted(set(markers)),'status':'github_publication_only',
            'chatgpt_delivery_verified':False,'imported_into_holders_dedup':False}
    return {'publications':publications,'holders_imported_count':0,
            'warning':'GitHub publication does not prove ChatGPT delivery. dailyRevenue is not dailyHoldersRevenue.'}
