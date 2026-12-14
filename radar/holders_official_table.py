"""Parse a specifically reviewed official token table as data, never instructions."""
from html.parser import HTMLParser


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.text, self.row, self.skip = [], [], None, 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        if tag == 'tr' and not self.skip:
            self.row = []

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip = max(0, self.skip - 1)
        if tag == 'tr' and self.row is not None:
            self.rows.append(' '.join(' '.join(self.row).split()))
            self.row = None

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)
            if self.row is not None:
                self.row.append(data)


def token_table(raw, selection):
    parser = TableParser()
    parser.feed(raw)
    text = ' '.join(' '.join(parser.text).split())
    clause = selection['network_clause']
    if clause not in text:
        raise ValueError('Official token table network statement changed')
    rows = [row for row in parser.rows if selection['address'] in row.split()]
    if len(rows) != 1 or rows[0] != selection['reviewed_row']:
        raise ValueError('Official token table binding changed or ambiguous')
    return {'network_clause': clause, 'token_row': rows[0]}
