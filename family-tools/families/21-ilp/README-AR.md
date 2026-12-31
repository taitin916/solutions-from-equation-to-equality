# عائلة ILP — خريطة إغلاق وحل شغال

**Ali Sheikh — co-authored Humanity**

أداة واحدة لعائلة البرمجة الخطية الصحيحة كلها: LP وILP الثنائية
والصحيحة العامة والمختلطة، والجزر متعددة الحدود بتتوجّه لأبوابها
الرخيصة، وكل إجابة معاها شهادتها.

- `CLOSURE-MAP-EN.md` — كل خلية في العائلة وسعرها وجزيرتها والطريق
  اللي الأداة بتاخده.
- `ilp.py` — الأداة (بايثون ٣، مكتبة قياسية بس، حساب كسري دقيق).
  `solve(model)` بيصنّف ويحل؛ وجنبها `lp_solve` و`classify`
  و`presolve` و`generate_cover_cuts` و`heuristic`
  و`enumerate_solutions` و`count_optima` و`k_best`
  و`lexicographic` و`decision` و`iis` و`assignment` ومدققات
  الشهادات `check_solution` و`check_dual` و`check_farkas`.
  من سطر الأوامر: `python3 ilp.py model.json`.
- `DECLARATION-EN.md` — الإعلان، اتجمّد قبل
  أي تشغيل.
- `verify.py` — التحقق بالقوة الغاشمة وحلّال مستقل لكل خلية؛
  بيكتب `results.json` و`results.csv`. و`python3 verify.py --fresh`
  بيعيد ثلاث خلايا ببذور جديدة.
- `REPORT-AR.md` / `REPORT-EN.md` — تقرير الحل.
- `TRY-AND-AVOID-AR.md` / `TRY-AND-AVOID-EN.md` — جرّبوا الطرق دي /
  مش بننصح بالطرق دي.
- `RESERVATIONS-AR.md` / `RESERVATIONS-EN.md` — التحفظات المتناظرة،
  في الآخر.
- `MANIFEST.txt` — بصمات SHA-256 لكل ملف.

صيغة النموذج: قاموس فيه `sense` ‏("min"/"max") و`c` و`A`
و`senses` ‏("<=", ">=", "=") و`b` و`lb`/`ub` ‏(None يعني لا نهائي)
و`integrality` ‏("continuous"/"integer"/"binary"). الأرقام ممكن
تكون صحيحة أو عشرية (تتقرا من نصها العشري: 0.1 يعني 1/10 بالضبط)
أو نص كسر ("3/7") أو Fraction.

التحفظ مرة واحدة: الحزمة دي بتقدّم نفسها صحيحة وكاملة داخل نطاقها
المعلن؛ جرّبوها وناقشوها مع علماء وباحثين ومصادر موثوقة وارجعوا
باللي تلاقوه.
