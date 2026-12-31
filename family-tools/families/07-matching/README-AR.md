# عائلة المطابقة — خريطة إغلاق وحل شغال

**Ali Sheikh — co-authored Humanity**

أداة واحدة `matching_tool.py` بتقفل عائلة المطابقة كلها: كل حالة
بتتوجّه لبابها الدقيق وترجع بشهادتها.

جرّب بنفسك:

```bash
python3 matching_tool.py     # عرض سريع لأربعة أبواب
python3 verify.py            # التحقق الكامل: 18 خلية ضد مرجع مستقل
```

من الكود:

```python
from matching_tool import solve
solve("bipartite", n_left=3, n_right=3,
      edges=[(0, 0), (0, 1), (1, 1), (2, 2)])
solve("general", n=5, edges=[(0, 1), (1, 2), (2, 0), (2, 3), (3, 4)])
solve("assignment", weights=[[9, 2, 7], [6, 4, 3], [5, 8, 1]])
solve("grid", rows=4, cols=4)
```

ملفات الحزمة: خريطة الإغلاق `CLOSURE-MAP-EN.md`، التقرير
`REPORT-AR.md`، الإعلان المجمّد `DECLARATION-EN.md` وقفله،
الأداة والتحقق ونتائجه `results.json`/`results.csv`،
`TRY-AND-AVOID` بالعربي والإنجليزي، التحفظات أخيرًا
و`MANIFEST.txt` بالهاشات.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
