import json

from framework.base_classes import Parser
from framework.base_classes import Page

class PdfParser(Parser, parser_type="pdf"):
    def __init__(self, parser_type: str):
        self.parser_type = parser_type
    @staticmethod
    def build_lines(page: Page) -> dict[float, str]:
        # build lines for a given page
        y = None
        line = ''
        lines = {}
        for word in page.words:
            current_y = round(word['top'], 2)
            if y is None:
                y = current_y
                line += word['text']
            elif y == current_y:
                line += " " + word['text']
            else:
                lines[y] = line.replace("(cid:127)", "•")
                y = current_y
                line = word['text']
        if line:
            lines[y] = line.replace("(cid:127)", "•")
        return lines
    @staticmethod
    def build_paras(page: Page) -> list[str]:
        # build paragraphs for the given page
        lines = PdfParser.build_lines(page)

        GAP_THRESHOLD = 6.0
        paras = []
        current_para = ""
        previous_y = None
        sorted_y = sorted(lines.keys())
        previous_char_height = 0

        for y in sorted_y:
            #y == key == y-co_ord
            line = lines[y]

            if previous_y is None:
                current_para = line
            else:
                #calculate gap based previous character and previous Y
                if previous_char_height:
                    gap = y - (previous_y+previous_char_height)
                else:
                    gap = y - previous_y

                if gap > GAP_THRESHOLD:
                    paras.append(current_para)
                    current_para = line
                else:
                    current_para += " " + line
            #save current as previosu 
            previous_y = y
            #save current font size a previous
            #need font size of the 1st char on this line
            # first find this lines characters
            line_chars = [
                    char for char in page.chars
                    if round(char['top'], 2) == y
            ]
            # now find the first char's character size
            if line_chars:
                previous_char_height = line_chars[0]['bottom'] - line_chars[0]['top']
            else:
                previous_char_height = 0

        if current_para:
            paras.append(current_para)
        # list of para's
        return paras
    def parse_words(self, page: Page) -> list[dict]:
        return page.words
    def dump_words(self, page: Page) -> None:
        for word in page.words:
            print(word['text'])
    def parse_lines(self, page: Page) -> dict[float, str]:
        return PdfParser.build_lines(page)
    def dump_lines(self, page: Page) -> None:
        lines = self.build_lines(page)
        js = json.dumps(lines, indent=4, sort_keys=True)
        print(js)
    def parse_paras(self, page:Page) -> list[str]:
        return PdfParser.build_paras(page)
    def dump_paras(self, page:Page) -> None:
        paras = PdfParser.build_paras(page)
        for para in paras:
            print(f"{para}\n")
    def dump_pages(self, pages: list[Page]) ->None:
        for page in pages:
            print(page.page_number)


