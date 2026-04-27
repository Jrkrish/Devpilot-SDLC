"""Quick test: can DEFAULT_HLD_FORMAT survive .format() without crashing?"""
import re, sys
src = open("src/dev_pilot/graph/hld_graph_builder.py", encoding="utf-8").read()
m = re.search(r'DEFAULT_HLD_FORMAT\s*=\s*"""(.+?)"""', src, re.DOTALL)
if not m:
    print("ERROR: Could not find DEFAULT_HLD_FORMAT"); sys.exit(1)
fmt = m.group(1)
print(f"Found DEFAULT_HLD_FORMAT ({len(fmt)} chars)")

# Find all single braces
for i, ch in enumerate(fmt):
    if ch == '{':
        if i+1 < len(fmt) and fmt[i+1] == '{':
            continue  # escaped
        if i > 0 and fmt[i-1] == '{':
            continue  # second half of escape
        context = fmt[max(0,i-30):i+30].replace('\n', '\\n')
        print(f"  UNESCAPED '{{' at pos {i}: ...{context}...")
    elif ch == '}':
        if i+1 < len(fmt) and fmt[i+1] == '}':
            continue
        if i > 0 and fmt[i-1] == '}':
            continue
        context = fmt[max(0,i-30):i+30].replace('\n', '\\n')
        print(f"  UNESCAPED '}}' at pos {i}: ...{context}...")

try:
    fmt.format()
    print("\nSUCCESS: .format() works fine with no args")
except (ValueError, KeyError) as e:
    print(f"\nFAILED: {e}")
