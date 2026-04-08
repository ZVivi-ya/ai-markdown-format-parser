import re

def preprocess_text(text: str) -> str:
    """
    对输入文本进行预处理，包括编码检测与转换（假设输入已为UTF-8）、
    特殊字符清理、统一换行符等。
    """
    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    # 移除BOM头 (如果存在)
    if text.startswith('\ufeff'):
        text = text[1:]

    # 统一换行符为 LF
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    # 移除连续的多个空行，只保留一个
    text = re.sub(r'\n{3,}', '\n\n', text)

    # 移除行尾空格，但避免影响代码块或特定格式
    # 匹配除了代码块内部和表格分隔线之外的行尾空格
    # 这是一个复杂的问题，这里采取一个更安全的策略：只移除非代码块、非表格行的行尾空格
    # 暂时禁用通用行尾空格移除，因为它可能与Markdown语法冲突，例如表格分隔线。
    # text = re.sub(r'[ \t]+(?=\n)', '', text)

    # 规范化Markdown标题，确保 # 后有一个空格
    # 避免将 ##Title 转换为 ## Title
    text = re.sub(r'(#{1,6})(?=\S)', r'\1 ', text)

    # 规范化列表符号，确保 - * + 后有一个空格
    # 修正：避免将 ** 加粗标记中的 * 后面加上空格
    # 只有当 * - + 位于行首且后面紧跟非空格字符时才添加空格
    text = re.sub(r'^([*+-])(?!\1)(?=\S)', r'\1 ', text, flags=re.MULTILINE)
    
    # 确保 --- 水平线不被错误处理成 - - -
    # mistune 应该能正确处理 ---，所以这里不需要特别的预处理。

    return text

if __name__ == '__main__':
    test_text_1 = """
#Title One
This is a paragraph.
-Item1
- Item2
    
    
```python
print('hello')
```

Another paragraph.

    """

    test_text_2 = """
###Heading Three   
This has some  trailing spaces.  
* Item A
*Item B

    Line with leading spaces
**加粗文本**
---
"""
    
    print("--- Test Text 1 (Original) ---")
    print(test_text_1)
    print("\n--- Test Text 1 (Preprocessed) ---")
    print(preprocess_text(test_text_1))

    print("\n--- Test Text 2 (Original) ---")
    print(test_text_2)
    print("\n--- Test Text 2 (Preprocessed) ---")
    print(preprocess_text(test_text_2))
