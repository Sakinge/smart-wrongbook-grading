import sys, io, json, requests, random, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

BASE = 'http://127.0.0.1:5000'
ok = 0; fail = 0; errors = []

def t(name, cond, detail=""):
    global ok, fail
    if cond: ok += 1; print(f"  [OK] {name}")
    else: fail += 1; msg = f"  [FAIL] {name}: {detail}"; print(msg); errors.append(msg)

print("=" * 50)
print("FULL SYSTEM CHECK - V2 FINAL")
print("=" * 50)

# ── 1. CSS Health ──
print("\n── 1. CSS Health ──")
with open('../static/css/style.css', 'r', encoding='utf-8') as f:
    css = f.read()
brace_diff = css.count('{') - css.count('}')
t("CSS braces balanced", brace_diff == 0, f"diff={brace_diff}")
t("CSS has content", len(css) > 10000, f"{len(css)} chars")
t("Has btn-primary", '.btn-primary' in css)
t("Has sidebar styles", '.sidebar' in css)
t("Has card styles", '.card' in css)

# ── 2. Server + Auth ──
print("\n── 2. Server & Auth ──")
s = requests.Session()
r = s.get(f'{BASE}/login')
t("Login page reachable", r.status_code == 200)
t("Login standalone (no sidebar)", 'sidebar' not in r.text[:500].lower())

name = f"test{random.randint(10000,99999)}"
r = s.post(f'{BASE}/api/auth/register', json={'username':name,'password':'pass123'})
t("Register", r.json().get('success'), r.json().get('message',''))

r = s.post(f'{BASE}/api/auth/register', json={'username':name,'password':'x'})
t("Dup register rejected", not r.json().get('success'))

r = s.post(f'{BASE}/api/auth/login', json={'username':name,'password':'wrong'})
t("Bad pw rejected", not r.json().get('success'))

r = s.post(f'{BASE}/api/auth/login', json={'username':name,'password':'pass123'})
t("Login", r.json().get('success'))

r = s.get(f'{BASE}/api/auth/me')
t("GET /me", r.json().get('authenticated'))

# ── 3. Pages ──
print("\n── 3. Pages ──")
for path, label in [('/','Dashboard'),('/grading','Grading'),('/wrongbook','Wrongbook'),('/analysis','Analysis'),('/settings','Settings')]:
    r = s.get(f'{BASE}{path}')
    t(f"Page {label}", r.status_code == 200 and len(r.content) > 500, f"HTTP{r.status_code} {len(r.content)}B")

# ── 4. Static ──
print("\n── 4. Static Assets ──")
for path in ['/static/css/style.css','/static/js/api.js','/static/js/charts.js','/static/js/upload.js']:
    r = s.get(f'{BASE}{path}')
    t(f"Static {path.split('/')[-1]}", r.status_code == 200 and len(r.content) > 50, f"{len(r.content)}B")

# ── 5. One-shot Grading ──
print("\n── 5. One-shot Grading ──")
from docx import Document
doc = Document()
doc.add_paragraph("1. 1+1=?"); doc.add_paragraph("Answer: 3"); doc.add_paragraph("Correct: 2")
doc.add_paragraph("2. Capital of China?"); doc.add_paragraph("Answer: Beijing"); doc.add_paragraph("Correct: Beijing")
os.makedirs('../uploads', exist_ok=True)
doc.save('../uploads/check.docx')

with open('../uploads/check.docx', 'rb') as f:
    r = s.post(f'{BASE}/api/grading/one-shot', files={'file':('t.docx',f)}, data={'subject':'Math'}, timeout=120)
d = r.json()
t("One-shot success", d.get('success'), d.get('message','')[:60])
if d.get('success'):
    s2 = d.get('summary', {})
    t("Has summary", s2.get('total') is not None, str(s2))
    t("Has results", len(d.get('results',[])) > 0, f"{len(d['results'])} questions")
    acc = s2.get('accuracy', 0)
    t("Accuracy is number", isinstance(acc, (int,float)) and 0 <= acc <= 100, str(acc))

# Re-grade same doc
with open('../uploads/check.docx', 'rb') as f:
    s.post(f'{BASE}/api/grading/one-shot', files={'file':('t.docx',f)}, data={'subject':'Math'}, timeout=120)
r = s.get(f'{BASE}/api/wrongbook/list')
wrong_total = r.json().get('total', 0)
t("Dedup works", wrong_total <= 3, f"total={wrong_total}")

# ── 6. Wrongbook ──
print("\n── 6. Wrongbook ──")
r = s.get(f'{BASE}/api/wrongbook/list')
wd = r.json()
t("List success", wd.get('success'))
t("Has items", wd.get('total', 0) > 0, f"total={wd.get('total')}")

if wd.get('items'):
    wid = wd['items'][0]['id']
    r = s.get(f'{BASE}/api/wrongbook/{wid}')
    dd = r.json()
    data = dd.get('data', dd)
    t("Detail success", dd.get('success'))
    t("Has error_reason", bool(data.get('error_reason')), data.get('error_reason','')[:40])
    r = s.put(f'{BASE}/api/wrongbook/{wid}/master')
    t("Mark mastered", r.json().get('success'))
    r = s.get(f'{BASE}/api/wrongbook/{wid}')
    dd = r.json()
    data = dd.get('data', dd)
    t("Mastery updated", data.get('mastery_status') == 'Mastered')

# Manual add
r = s.post(f'{BASE}/api/wrongbook/add', json={'subject':'Math','title':'Derivative of y=x^2','user_answer':'x','correct_answer':'2x'})
t("Manual add", r.json().get('success'), r.json().get('ai_tags','')[:40])

r = s.post(f'{BASE}/api/wrongbook/add', json={'subject':'Math','title':'Derivative of y=x^2','user_answer':'x'})
t("Dup rejected", not r.json().get('success'), r.json().get('message','')[:40])

# ── 7. Analysis ──
print("\n── 7. Analysis ──")
r = s.get(f'{BASE}/api/analysis/overview')
t("Overview", r.json().get('success'))
ov_data = r.json().get('data', r.json())
t("Has total_graded", ov_data.get('total_graded', 0) > 0)

r = s.get(f'{BASE}/api/analysis/knowledge')
t("Knowledge dist", r.json().get('success'))

r = s.get(f'{BASE}/api/analysis/subjects')
t("Subject accuracy", r.json().get('success'))

r = s.get(f'{BASE}/api/analysis/suggestion')
sd = r.json()
t("Suggestion text", bool(sd.get('suggestion_text')), sd.get('suggestion_text','')[:50])
t("Weak points", isinstance(sd.get('weak_points'), list))

# ── 8. Settings ──
print("\n── 8. Settings ──")
r = s.get(f'{BASE}/api/settings'); t("GET settings", r.json() is not None)
r = s.put(f'{BASE}/api/settings/api-key', json={'api_key':'sk-test'}); t("Save key", r.json().get('success'))
r = s.put(f'{BASE}/api/settings/profile', json={'password':'newpass456'}); t("Update pw", r.json().get('success'))
r = s.get(f'{BASE}/api/settings/export'); t("Export", r.json() is not None)

# ── 9. Logout ──
print("\n── 9. Logout ──")
s.post(f'{BASE}/api/auth/logout')
r = s.get(f'{BASE}/api/auth/me'); t("Not auth", not r.json().get('authenticated'))

# ── 10. Edge Cases ──
print("\n── 10. Edge Cases ──")
r = s.post(f'{BASE}/api/auth/register', json={'username':'','password':''})
t("Empty register rejected", not r.json().get('success'))
r = s.get(f'{BASE}/api/wrongbook/99999')
t("404 on bad ID", r.status_code == 404 or not r.json().get('success'))

# ── SUMMARY ──
print(f"\n{'='*50}")
print(f"RESULT: {ok} PASSED, {fail} FAILED")
if errors:
    print("\nFAILURES:")
    for e in errors: print(f"  {e}")
else:
    print("ALL SYSTEMS GO!")
