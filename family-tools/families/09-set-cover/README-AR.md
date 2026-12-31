# عائلة تغطية المجموعات — خريطة إغلاق وأداة واحدة شغالة

**Ali Sheikh — co-authored Humanity**

أداة واحدة للعائلة كلها: التغطية الأرخص والموزونة وغير الموزونة،
قرار التغطية بـk مجموعة على الأكثر أو داخل ميزانية، التغطية
التامة (تقسيم الكون)، مسألة الضرب (hitting set)، أقصى تغطية
بميزانية، التغطية الجزئية، التغطية المتعددة، عدّ التغطيات وعدّ
التغطيات الصغرى، والتقريب الجشع بشهادة حد أدنى. الحالة بتتصنف
الأول: المجموعات الفترية والعائلات الصفائحية لبرمجة ديناميكية
متعددة الحدود، والكون الصغير لـDP على المجموعات الجزئية، وk
الصغيرة لتفرع معاملي، والباقي لمحرك تفرع وحد دقيق بحدَّي تعبئة
وثنائي.

## الاستخدام

```python
from set_cover import SetCover, hitting_set

sc = SetCover(universe=[0, 1, 2], sets=[[0, 1], [1, 2], [0, 2]],
              costs=[3, 3, 4])
sc.classify()       # البنية والطريق المختار
sc.min_cost()       # أرخص تغطية وطريقها
sc.decision(k=2)    # ينفع؟ والشاهد؟
sc.exact_cover()    # تقسيم تام، الأرخص
sc.max_coverage(k=1)
sc.partial(t=2)     # غطِّ t على الأقل، الأرخص
sc.multicover(r=2)  # كل عنصر مرتين على الأقل
sc.count_covers(); sc.count_min_covers()
sc.greedy()         # تغطية + شهادة حد أدنى + حد النسبة
hitting_set([[0, 1], [1, 2]])
```

أو من سطر الأوامر بملف JSON فيه الحالة والوضع (`mode`):
`min_cost`، `decision`، `exact_cover`، `max_coverage`،
`partial`، `multicover`، `count_covers`، `count_min_covers`،
`greedy`، `classify`، `hitting_set`.

## الملفات

- `CLOSURE-MAP-EN.md` — كل خلية وسعرها وجزيرتها وطريقها.
- `DECLARATION-EN.md` — الإعلان متجمد قبل أي تشغيل.
- `set_cover.py` — الأداة (بايثون ٣٫١٢، مكتبة قياسية بس).
- `verify.py` — كل خلية ضد القوة الغاشمة؛ بيكتب `results.json`
  و`results.csv` و`timings.json`.
- `REPORT-AR.md` / `REPORT-EN.md` — التقرير.
- `TRY-AND-AVOID-AR.md` / `TRY-AND-AVOID-EN.md` — جرّبوا / تجنّبوا.
- `RESERVATIONS-AR.md` / `RESERVATIONS-EN.md` — التحفظات، أخيرًا.
- `MANIFEST.txt` — هاش SHA-256 لكل ملف.

*تحفظ واحد: الحل ده متقدم صحيح وكامل في نطاقه المعلن؛ جرّبوه
وناقشوه مع علماء وباحثين ومصادر موثوقة وارجعوا باللي تلاقوه.*

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
