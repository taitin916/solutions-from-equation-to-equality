# عائلة التدفق — خريطة الإغلاق والأداة الشغالة

حل عائلة التدفق كلها في أداة واحدة: كل خلية أحادية السلعة ليها باب
متعدد الحدود وشهادة بتثبت الإجابة في مكانها (قطع، غطاء، جهود، شجرة
Gomory-Hu)، وخلايا الشاطئ الصعب مسمّاة بنظرياتها من غير تقريب صامت.

- `CLOSURE-MAP-EN.md` — خريطة الإغلاق: كل خلية وحالتها وبابها.
- `REPORT-AR.md` / `REPORT-EN.md` — التقرير والأرقام.
- `DECLARATION-EN.md` — الإعلان المجمّد قبل
  التشغيل وقفله.
- `flow_tool.py` — الأداة. شغّلها مباشرة لعرض صغير، أو استورد
  دوالها: `max_flow`, `min_cost_flow`, `circulation`,
  `bipartite_matching`, `disjoint_paths`, `gomory_hu`,
  `max_flow_general`, `sensitivity`, `route`.
- `verify.py` — التحقق المستقل ضد القوة الغاشمة؛ بيكتب
  `results.csv` و`results.json`.
- `TRY-AND-AVOID-AR.md` / `TRY-AND-AVOID-EN.md` — جرّبوا الطرق دي /
  مش بننصح بالطرق دي.
- `RESERVATIONS-AR.md` / `RESERVATIONS-EN.md` — التحفظات، أخيرًا.
- `MANIFEST.txt` — هاشات SHA-256 لكل ملف.

جرّبها على شبكاتك وارجع بما تلقاه.
