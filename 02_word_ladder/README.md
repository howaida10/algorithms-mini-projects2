# Word Ladder

**الفكرة (من صفحة Graph):** تحويل كلمة لكلمة تانية بتغيير حرف واحد في كل خطوة،
وكل كلمة في الطريق لازم تكون كلمة حقيقية موجودة في القاموس. المطلوب: **أقصر**
سلسلة، والجواب على طول من BFS.

مثال:

```
paper -> piper -> pipes -> piles -> pills -> hills -> hells -> sells
      -> seals -> sears -> stars -> stare -> store -> stone
```

## بيشتغل إزاي

- كل كلمة عقدة، وكل كلمتين بينهم فرق حرف واحد بينهم ضلع.
- **BFS** من كلمة البداية: أول مرة نوصل لكلمة النهاية تكون أقصر سلسلة، لأن BFS
  بيكتشف الكلمات بترتيب عدد الخطوات.
- بدل ما نقارن كل كلمة بكل الكلمات (وده O(N²) ومليون مقارنة)، بنبني فهرس
  wildcard: كل كلمة بتتحفظ تحت أنماط زي `p*p*r` و`pa*er`، فالجيران بيتجابوا
  في O(L²) بدل O(N).
- زيادة على المطلوب: **bidirectional BFS** (بحث من الطرفين، كل مرة نوسّع الجهة
  الأصغر). بيوصل لنفس طول السلسلة بالظبط، بس بيزور كلمات أقل بكتير.

## التشغيل

```bash
python main.py paper stone                 # سلسلة واحدة
python main.py --algo bidirectional paper stone
python main.py --demo                      # أربع سلاسل جاهزة
python main.py --benchmark                 # مقارنة BFS مع bidirectional
python main.py --full paper stone          # على القاموس الكبير (15,921 كلمة)
python main.py --dict my_words.txt stone money
```

### مثال ناتج

```
 Steps      : 13   (words in chain: 14)
 Visited    : 1425 words
 Time       : 2.7 ms
```

## الملفات

| الملف | إيه فيه |
|-------|---------|
| `word_ladder.py` | الـ WordGraph، فهرس الـwildcard، BFS، bidirectional BFS، التحقق من السلسلة |
| `main.py` | واجهة الأوامر + المقارنة |
| `data/words5_common.txt` | 3,088 كلمة شائعة من 5 حروف (الافتراضي) |
| `data/words5_full.txt` | 15,921 كلمة من 5 حروف |
| `data/words4_common.txt` | 1,997 كلمة من 4 حروف |
| `data/README.md` | مصادر القواميس |
| `tests/test_word_ladder.py` | 15 اختبار |
| `REPORT.md` | التقرير الكامل بالأرقام |

## الاختبارات

```bash
python -m unittest discover -s tests -v
```

## ملاحظة

القاموس الافتراضي كلمات شائعة، فالمسلّات طبيعية. القاموس الكبير (`--full`) فيه
كلمات نادرة/قديمة، فممكن تظهر كلمة زي `coney` في نص السلسلة؛ دي كلمة إنجليزي
حقيقية ومش خطأ في الخوارزمية.
