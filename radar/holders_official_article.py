"""Pin a complete reviewed article, its heading and links; exclude site chrome."""
from html.parser import HTMLParser


def project_article(raw, selection):
    class Article(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.count=0;self.active=False;self.closed=False;self.skip=0
            self.text=[];self.links=[];self.headings=[];self.heading=None
        def handle_starttag(self, tag, attrs):
            if tag=='article':
                self.count+=1
                if self.active:raise ValueError('Nested official article')
                self.active=True
            if not self.active:return
            if tag in ('script','style'):self.skip+=1
            if not self.skip:
                if tag=='h1':
                    if self.heading is not None:raise ValueError('Nested heading')
                    self.heading=[]
                if tag=='a':
                    hrefs=[v for k,v in attrs if k=='href']
                    if len(hrefs)!=1 or not isinstance(hrefs[0],str):
                        raise ValueError('Ambiguous official link')
                    self.links.append(hrefs[0])
        def handle_endtag(self,tag):
            if not self.active:return
            if tag in ('script','style'):
                self.skip=max(0,self.skip-1)
            if tag=='h1' and self.heading is not None:
                self.headings.append(' '.join(' '.join(self.heading).split()));self.heading=None
            if tag=='article':
                if self.skip or self.heading is not None:raise ValueError('Incomplete official article')
                self.active=False;self.closed=True
        def handle_data(self,data):
            if self.active and not self.skip:
                self.text.append(data)
                if self.heading is not None:self.heading.append(data)
    parser=Article();parser.feed(raw);parser.close()
    if parser.count!=1 or parser.active or not parser.closed or parser.headings!=[selection['heading']]:
        raise ValueError('Official article missing or ambiguous')
    return {'heading':parser.headings[0], 'text':' '.join(' '.join(parser.text).split()),
            'links':parser.links}
