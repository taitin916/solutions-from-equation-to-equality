# عائلة SAT — خريطة إغلاق وأداة واحدة شغالة

**Ali Sheikh — co-authored Humanity**

حل داخل نطاقه المعلن، لا تجربة تنتظر حكمًا: خريطة العائلة كلها
مقفولة بنظرية شيفر (كل لغة قيود بوليانية إما سهلة — 0-valid أو
1-valid أو Horn أو dual-Horn أو 2-CNF أو XOR — أو NP-complete)،
وأداة واحدة `sat_family.py` بتتعرف على جزيرة كل حالة وتوجّهها
لخوارزميتها متعددة الحدود، والباقي لمحرك DPLL دقيق.

اللي ما اتسألش اتبنى أولًا: الجزر السهلة الخمس، التصنيف، العدّ
الدقيق، التعداد، MaxSAT الموزون، تفسير MUS، الـbackbone، أصغر
نموذج معجميًا، الاستلزام والتكافؤ، العيّنة المنتظمة الدقيقة،
والافتراضات. بعدها اللي اتسأل قبل كده رجع من نفس الأداة: 3-SAT
العامة عند العتبة، تنبؤ باب المزروعة، وحالات منظمة.

## الاستعمال

```
python3 sat_family.py instance.cnf --count --backbone
python3 sat_family.py instance.cnf --mus
python3 verify.py
```

أو كمكتبة: `solve`, `count`, `classify`, `maxsat`, `mus`,
`backbone`, `lex_smallest`, `entails`, `equivalent`,
`uniform_sample`, `solve_xor`, `door_prediction`.

الملفات: `CLOSURE-MAP-EN.md` الخريطة، `REPORT-AR.md` التقرير،
`DECLARATION-EN.md` الإعلان المجمّد قبل التشغيل،
`TRY-AND-AVOID-AR/EN.md`، `RESERVATIONS-AR.md` التحفظات أخيرًا،
`results.json/csv` الأرقام من السكريبت.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
