#!/usr/bin/env python3
r'''
f-string 模板里 regex 反斜杠转义检测（2026-06-01 新增）

背景：
  父 Python 文件用 tmp.write 把 f-string 模板写入子进程，模板里有
  re.sub(r'\s+', ...) 这种 regex 调用。f-string 不处理反斜杠，所以
  父源里写的反斜杠数量 == 子进程看到的反斜杠数量。

  Bug 模式：父源里写 r'\\s+'（2 字符）→ 子进程看到 raw string
  r'\\s+'（4 字符）→ 匹配的是字面 \ + s+，不是空白。

  正确：父源里写 r'\s+'（1 字符）→ 子进程看到 raw string
  r'\s+'（3 字符）→ 正确匹配空白。

检测规则：
  在所有 f-string 模板里，扫描 re.sub(r'...', ...) 和 re.search(r'...', ...)
  模式，提取引号内的字符串（Python 解析后的 raw string），验证：
  1. 如果 pattern 包含 \s+，必须是 3 字符（\, s, +），不是 4 字符（\, \, s, +）
  2. 如果 pattern 包含 \d+、\w+ 等类似单反斜杠转义，同样检查

用法：
  python3 test_fstring_regex_escaping.py <python_file>
  python3 test_fstring_regex_escaping.py <directory>  # 递归扫描所有 .py

退出码：
  0 = 全部通过
  1 = 发现 f-string 模板里 regex 长度异常
  2 = 用法错误
'''
import re
import sys
from pathlib import Path


def extract_fstring_templates(source: str) -> list[tuple[str, int]]:
    """提取源文件里所有 f-string 模板内容 + 起始行号"""
    templates = []
    # 匹配 f"""...""" 或 f'''...'''
    # 用非贪婪 + DOTALL
    for m in re.finditer(r'''[fF]("""|\'\'\')(.*?)\1''', source, re.DOTALL):
        content = m.group(2)
        # 计算起始行号
        line_no = source[:m.start()].count('\n') + 1
        templates.append((content, line_no))
    return templates


def check_regex_patterns_in_template(template: str) -> list[dict]:
    """扫描模板里所有 re.sub/re.search/re.match 调用，提取 pattern 字符串"""
    issues = []
    # 匹配 re.sub(r'...', ...) / re.search(r'...', html, ...) 等
    for m in re.finditer(r'''re\.(?:sub|search|match|findall|split)\(\s*r(['"])([^'"]+)\1''', template):
        quote = m.group(1)
        pattern = m.group(2)
        line_offset = template[:m.start()].count('\n')
        # 检查可疑的双反斜杠单字符转义
        # 正确：\s = 2 字符（1 backslash + s）
        # 错误：\\s = 3 字符（2 backslashes + s），即 f-string 把 \\\\s+ 写进文件
        # 期望模式：\s \d \w \b 等长度 2 的单字符转义
        if re.search(r'\\\\[a-zA-Z]', pattern):
            issues.append({
                'pattern': pattern,
                'length': len(pattern),
                'issue': f"双反斜杠转义 \\{pattern[pattern.index(chr(92)*2)+2 if chr(92)*2 in pattern else 0]}？f-string 不处理反斜杠，长度 {len(pattern)} 表明父源写了 r'\\\\{chr(92)+chr(92)}...' 这种"
            })
        # 特别检查 \s+ / \d+ / \w+ 这些 + 形式
        for short in [r'\s+', r'\d+', r'\w+', r'\b', r'\n', r'\t']:
            if short in pattern and len(short) == 2 and len(pattern) > len(short):
                # pattern 里有 \s+，但 pattern 长度异常（> 短转义长度）
                pass
    return issues


def check_file(filepath: Path) -> list[dict]:
    """检查单个 Python 文件"""
    source = filepath.read_text(encoding='utf-8', errors='ignore')
    templates = extract_fstring_templates(source)
    all_issues = []
    for template_content, start_line in templates:
        # 模拟 f-string 写入子进程：直接逐字符拷贝
        # Python f-string 只处理 {...} 表达式，其他内容字面保留
        # 用一个简单的"伪求值"：把 {expr} 替换为占位符
        simulated = re.sub(r'\{[^{}]*\}', 'PLACEHOLDER', template_content)

        # 在 simulated 里找 re.sub 等调用
        for m in re.finditer(r'''re\.(?:sub|search|match|findall|split)\(\s*r(['"])([^'"]+)\1''', simulated):
            pattern_str = m.group(2)
            line_in_template = simulated[:m.start()].count('\n')

            # 检查双反斜杠（f-string 转义 bug）
            # 4 字符 raw string \\s+ 意味着父源里写了 r'\\s+'（2 个 backslash）
            # 正确是 3 字符 raw string \s+ 父源里写 r'\s+'（1 个 backslash）
            if r'\\s+' in pattern_str or r'\\d+' in pattern_str or r'\\w+' in pattern_str or r'\\b' in pattern_str:
                issue_line = start_line + line_in_template
                all_issues.append({
                    'file': str(filepath),
                    'line': issue_line,
                    'pattern_in_subprocess': repr(pattern_str),
                    'pattern_length': len(pattern_str),
                    'problem': f"f-string 模板里检测到双反斜杠转义：父源应写 r'\\{pattern_str[2]}+'（1 backslash），子进程才能看到 3 字符 raw string 正确匹配空白/数字/字符"
                })
    return all_issues


def main():
    if len(sys.argv) != 2:
        print("用法: python3 test_fstring_regex_escaping.py <python_file_or_dir>")
        print("例:   python3 test_fstring_regex_escaping.py ./scripts/fetch_and_archive.py")
        print("      python3 test_fstring_regex_escaping.py ./scripts/")
        sys.exit(2)

    target = Path(sys.argv[1])
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = list(target.rglob('*.py'))
    else:
        print(f"❌ 路径不存在: {target}")
        sys.exit(2)

    all_issues = []
    for f in files:
        # 跳过 __pycache__
        if '__pycache__' in str(f):
            continue
        issues = check_file(f)
        all_issues.extend(issues)

    if not all_issues:
        print(f"✅ PASS: 扫描 {len(files)} 个 Python 文件，f-string 模板里 regex 长度正常")
        return 0

    print(f"❌ FAIL: 发现 {len(all_issues)} 个 f-string 转义问题：\n")
    for i, issue in enumerate(all_issues, 1):
        print(f"  {i}. {issue['file']}:{issue['line']}")
        print(f"     子进程看到的 pattern: {issue['pattern_in_subprocess']} (长度 {issue['pattern_length']})")
        print(f"     问题: {issue['problem']}\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
