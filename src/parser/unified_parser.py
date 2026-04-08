import mistune
import re
from typing import List, Dict, Any, Union

def parse_html_to_simple_ir(html_content: str) -> List[Dict[str, Any]]:
    """
    将 mistune 生成的 HTML 内容转换为一个简化的 IR (Intermediate Representation)。
    由于无法安装 BeautifulSoup，这里使用正则表达式和字符串处理。
    这是一个非常简化的版本，仅用于演示基本结构。
    """
    ir_nodes = []

    # 匹配标题 (h1-h6)
    for match in re.finditer(r'<h([1-6])>(.*?)</h\\1>', html_content, re.DOTALL):
        level = int(match.group(1))
        text = match.group(2).strip()
        ir_nodes.append({'type': f'heading', 'level': level, 'value': text})

    # 匹配脚注定义 (在处理普通段落之前)
    # Mistune renders footnote definitions in a <div class="footnotes"> block
    footnote_div_match = re.search(r'<div class="footnotes">(.*?)</div>', html_content, re.DOTALL)
    if footnote_div_match:
        footnote_content = footnote_div_match.group(1)
        for match in re.finditer(r'<li id="fn-(\d+)"><p>(.*?)<a href="#fnref-\d+" class="footnote">&#8617;</a></p></li>', footnote_content, re.DOTALL):
            ref_id = match.group(1)
            def_text = match.group(2).strip()
            ir_nodes.append({'type': 'footnote_definition', 'ref_id': ref_id, 'value': def_text})

    # --- Start: Inline Element Parsing Helper ---
    def _parse_inline_elements(text_content: str) -> List[Dict[str, Any]]:
        inline_nodes = []
        current_pos = 0
        
        # Regex for various inline elements, ordered by priority (e.g., shorter matches first, or specific ones)
        # Using non-greedy quantifiers (.*?)
        inline_patterns = [
            (r'<strong>(.*?)</strong>', 'strong'),
            (r'<em>(.*?)</em>', 'emphasis'),
            (r'<code>(.*?)</code>', 'code_inline'),
            # Mistune converts links to <a href="...">...</a>
            (r'<a href="(.*?)">(.*?)</a>', 'link'),
            # Footnote references are converted to <sup><a>...</a></sup>
            (r'<sup class="footnote-ref" id="fnref-(\d+)"><a href="#fn-(\d+)">\d+</a></sup>', 'footnote_ref'),
            (r'\$([^\$]+?)\$', 'math_inline'), # Inline math
        ]

        while current_pos < len(text_content):
            best_match = None
            best_match_type = None
            
            for pattern, node_type in inline_patterns:
                match = re.search(pattern, text_content[current_pos:], re.DOTALL)
                if match:
                    if not best_match or match.start() < best_match.start():
                        best_match = match
                        best_match_type = node_type
            
            if best_match:
                # Add preceding text as a 'text' node
                pre_text = text_content[current_pos : current_pos + best_match.start()]
                if pre_text:
                    inline_nodes.append({'type': 'text', 'value': pre_text})
                
                # Add the matched inline element
                if best_match_type == 'link':
                    inline_nodes.append({'type': best_match_type, 'href': best_match.group(1), 'value': best_match.group(2)})
                elif best_match_type == 'footnote_ref':
                    inline_nodes.append({'type': best_match_type, 'ref_id': best_match.group(1)})
                else:
                    inline_nodes.append({'type': best_match_type, 'value': best_match.group(1)})
                
                current_pos += best_match.end()
            else:
                # No more inline elements found, add remaining text as a 'text' node
                if text_content[current_pos:]:
                    inline_nodes.append({'type': 'text', 'value': text_content[current_pos:]})
                current_pos = len(text_content) # End the loop
        
        return inline_nodes
    # --- End: Inline Element Parsing Helper ---

    # 匹配段落 (处理内联和块级数学公式)
    # 找到所有可能的段落匹配，包括那些可能包含块级数学的
    all_paragraph_html_matches = list(re.finditer(r'<p>(.*?)</p>', html_content, re.DOTALL))
    
    for p_match in all_paragraph_html_matches:
        paragraph_full_html = p_match.group(0) # e.g., <p>content</p>
        paragraph_content_inner = p_match.group(1).strip() # e.g., content

        # 尝试在段落内容中查找块级数学公式
        # 注意：这里假设一个 <p> 标签内最多只有一个 $$...$$ 块级公式
        # 且 $$...$$ 内部不包含 <p> 标签
        block_math_pattern = r'(?P<pre_text>.*?)\s*\$\$(?P<math_content>.*?)\$\$\s*(?P<post_text>.*)'
        
        block_math_match = re.search(block_math_pattern, paragraph_content_inner, re.DOTALL)

        if block_math_match:
            pre_text = block_math_match.group('pre_text').strip()
            math_content = block_math_match.group('math_content').strip()
            post_text = block_math_match.group('post_text').strip()

            if pre_text:
                ir_nodes.append({'type': 'paragraph', 'children': _parse_inline_elements(pre_text)})
            
            ir_nodes.append({'type': 'math_block', 'value': math_content})
            
            if post_text:
                ir_nodes.append({'type': 'paragraph', 'children': _parse_inline_elements(post_text)})
        else:
            # 如果没有找到块级数学，则作为普通段落处理
            children = _parse_inline_elements(paragraph_content_inner)
            ir_nodes.append({'type': 'paragraph', 'children': children})

    # 匹配代码块
    for match in re.finditer(r'<pre><code(?: class="language-(\w+)")?>(.*?)</code></pre>', html_content, re.DOTALL):
        lang = match.group(1) if match.group(1) else None
        code = match.group(2).strip()
        ir_nodes.append({'type': 'code_block', 'lang': lang, 'value': code})

    # 匹配无序和有序列表
    # mistune 渲染列表时会生成 <ul><li>...</li></ul> 或 <ol><li>...</li></ol>
    # 我们匹配整个 <ul> 或 <ol> 块，然后在其内部匹配 <li>
    list_block_matches = list(re.finditer(r'<(ul|ol)>(.*?)</\1>', html_content, re.DOTALL))
    for list_block_match in list_block_matches:
        list_type = list_block_match.group(1)
        list_content = list_block_match.group(2)
        
        list_items = []
        for li_match in re.finditer(r'<li>(.*?)</li>', list_content, re.DOTALL):
            # 列表项内部可能包含段落或其他 inline 元素
            item_content = li_match.group(1).strip()
            # 列表项的内容也可能包含 inline 元素，甚至是一个完整的段落（<p>...</p>）
            # 为了简化，这里假设列表项内容直接是文本或包含 inline 元素，而不是嵌套的块级元素
            # 如果需要处理列表项中的嵌套段落，需要更复杂的递归解析
            list_items.append({'type': 'list_item', 'children': _parse_inline_elements(item_content)})
        
        if list_items:
            ir_nodes.append({'type': 'list', 'ordered': (list_type == 'ol'), 'children': list_items})

    # 匹配水平线
    if re.search(r'<hr>', html_content):
        ir_nodes.append({'type': 'hrule'})

    # 匹配表格 (非常简化，只提取表头和行内容，不解析单元格结构)
    table_match = re.search(r'<table>(.*?)</table>', html_content, re.DOTALL)
    if table_match:
        table_html = table_match.group(1)
        table_node = {'type': 'table', 'children': []}

        header_match = re.search(r'<thead>.*?<tr>(.*?)</tr>.*?</thead>', table_html, re.DOTALL)
        if header_match:
            header_cells = re.findall(r'<th>(.*?)</th>', header_match.group(1))
            table_node['children'].append({'type': 'table_header', 'cells': header_cells})
        
        body_match = re.search(r'<tbody>(.*?)</tbody>', table_html, re.DOTALL)
        if body_match:
            rows = re.findall(r'<tr>(.*?)</tr>', body_match.group(1), re.DOTALL)
            for row_html in rows:
                cells = re.findall(r'<td>(.*?)</td>', row_html)
                table_node['children'].append({'type': 'table_row', 'cells': cells})
        ir_nodes.append(table_node)

    return ir_nodes


def parse_markdown_to_ir(text: str) -> List[Dict[str, Any]]:
    """
    使用 mistune 将 Markdown 文本转换为 HTML，然后使用正则表达式将 HTML 转换为简化的 IR。
    """
    # 1. Markdown to HTML
    markdown = mistune.Markdown()
    html_output = markdown(text)

    print("\n--- Mistune HTML Output ---")
    print(html_output)

    # 2. HTML to simple IR using regex
    ir_result = parse_html_to_simple_ir(html_output)

    return ir_result

if __name__ == '__main__':
    test_markdown = """
# 这是一个标题

这是一个**加粗**的段落，包含一个`行内代码`。

```python
print("Hello, Markdown!")
```

- 列表项1
- 列表项2

$E=mc^2$

$$x^2 + y^2 = z^2$$

---

| Header 1 | Header 2 |
|----------|----------|
| Data 1   | Data 2   |
| Data 3   | Data 4   |

这是一个脚注[^1]。

[^1]: 这是一个脚注的定义。
"""

    print("--- Original Markdown ---")
    print(test_markdown)

    ir_result = parse_markdown_to_ir(test_markdown)
    print("\n--- Parsed IR (Mistune HTML + Regex Conversion) ---")
    import json
    print(json.dumps(ir_result, indent=2, ensure_ascii=False))
