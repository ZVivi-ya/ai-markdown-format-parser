from src.parser.preprocessor import preprocess_text
from src.parser.unified_parser import parse_markdown_to_ir
import json

def process_ai_response(raw_text: str):
    """
    处理 AI 回复的入口函数：
    1. 预处理文本
    2. 解析 Markdown 为 AST
    3. (未来) 特殊内容处理
    4. (未来) 格式自动修复
    """
    print("--- 原始输入 ---")
    print(raw_text)

    # 1. 预处理文本
    print("\n--- 预处理后文本 ---")
    preprocessed_text = preprocess_text(raw_text)
    print(preprocessed_text)

    # 2. 解析 Markdown 为 AST (Tokens)
    print("\n--- 解析后的 AST (Tokens) ---")
    ir_nodes = parse_markdown_to_ir(preprocessed_text)
    print(json.dumps(ir_nodes, indent=2, ensure_ascii=False))

    return ir_nodes

if __name__ == '__main__':
    # 示例 AI 回复内容
    sample_ai_response = """
# 这是一个AI的回复

这是一段**重要的**信息。

- 项目1
-项目2

```python
print("Hello, World!")
```

一些数学公式：$x^2 + y^2 = z^2$

更复杂的公式：
$$ \int_0^1 x^2 dx = \frac{1}{3} $$

---   

Table Example:

| Header 1 | Header 2 |
|----------|----------|
| Data 1   | Data 2   |
| Data 3   | Data 4   |

这是一个脚注[^1]。

[^1]: 这是一个脚注的定义。
"""

    print("开始处理 AI 回复示例...")
    processed_ast = process_ai_response(sample_ai_response)
    print("\n处理完成。")
