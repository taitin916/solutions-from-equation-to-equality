# أدوات العائلات — إحدى وعشرون عائلة، أداة شغالة لكل واحدة

**Ali Sheikh — co-authored Humanity**

كل عائلة تحت حزمة كاملة: خريطة إغلاق للعائلة، وأداة واحدة شغالة،
والإعلان المكتوب قبل التشغيل، والنتائج المقاسة، وتقرير، وجرّبوا
وتجنّبوا، والتحفظات أخيرًا. كل أداة بايثون 3 بالمكتبة القياسية فقط،
وكل رقم يعاد تشغيله بالمدقق المذكور في صفه.

| # | العائلة | الأداة | الفحص |
|---|---|---|---|
| 01 | [المجموع الجزئي](families/01-subset-sum/) | `family_tool.py` | `python3 experiment.py` |
| 02 | [SAT](families/02-sat/) | `sat_family.py` | `python3 verify.py` |
| 03 | [الحقيبة](families/03-knapsack/) | `knapsack_tool.py` | `python3 run.py` |
| 04 | [أقصر مسار](families/04-shortest-path/) | `shortest_path.py` | `python3 verify.py` |
| 05 | [التدفق](families/05-flow/) | `flow_tool.py` | `python3 verify.py` |
| 06 | [تحليل الأعداد](families/06-factorization/) | `factor_tool.py` | `python3 verify.py` |
| 07 | [المطابقة](families/07-matching/) | `matching_tool.py` | `python3 verify.py` |
| 08 | [البائع المتجول](families/08-tsp/) | `tsp_tool.py` | `python3 run.py` |
| 09 | [تغطية المجموعات](families/09-set-cover/) | `set_cover.py` | `python3 verify.py` |
| 10 | [الجدولة](families/10-scheduling/) | `scheduling_family.py` | `python3 verify.py` |
| 11 | [قطع الشبكات](families/11-network-cuts/) | `cuts_tool.py` | `python3 run.py` |
| 12 | [تلوين الرسوم](families/12-graph-colouring/) | `graph_coloring.py` | `python3 verify.py` |
| 13 | [تجزئة الأعداد](families/13-number-partitioning/) | `partition_tool.py` | `python3 run.py` |
| 14 | [ضرب المصفوفات](families/14-matrix-multiplication/) | `matrix_mult.py` | `python3 verify.py` |
| 15 | [هاميلتون](families/15-hamiltonian/) | `hamiltonian.py` | `python3 verify.py` |
| 16 | [أقرب زوج](families/16-closest-pair/) | `closest_pair.py` | `python3 verify.py` |
| 17 | [الزمرة](families/17-clique/) | `clique.py` | `python3 verify.py` |
| 18 | [غطاء الرؤوس](families/18-vertex-cover/) | `vertex_cover.py` | `python3 verify.py` |
| 19 | [شتاينر](families/19-steiner/) | `steiner.py` | `python3 verify.py` |
| 20 | [تعبئة الصناديق](families/20-bin-packing/) | `bin_packing.py` | `python3 verify.py` |
| 21 | [البرمجة الخطية الصحيحة](families/21-ilp/) | `ilp.py` | `python3 verify.py` |

أول ثلاث عشرة عائلة تشتغل في المتصفح أيضًا:
[`../docs/index.html`](../docs/index.html) — اختر عائلة، عدّل مدخل
JSON، وشغّل. `adapters.py` هو مدخل JSON الواحد الذي تستعمله الصفحة،
على النسخ في `tools/`؛ و`python3 verify.py` يفحص الأمثلة الثلاثة عشر
وأن الصفحة تضمّنها بالبايت. و`families-light-astra-20261230.zip` هي
الحزمة الخفيفة لأول ثلاث عشرة: ملاحظة وأداة لكل واحدة، وجدول العائلات.

تحفظ واحد، مرة واحدة: حدود مدخلات المتصفح ووقف العشرين ثانية ينطبقان
على الصفحة؛ الحالات الأكبر للأدوات نفسها محليًا.
