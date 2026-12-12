# مشاريع صغيرة في الخوارزميات | Algorithms Mini Projects

**الاسم:** `[اكتب اسمك هنا]`
**الرقم الجامعي:** `[اكتب رقمك الجامعي هنا]`
**المادة:** Algorithms
**التاريخ:** ديسمبر 2026

---

## 1. نظرة سريعة

ثلاثة مشاريع صغيرة، كل واحد في فولدر لوحده، كلها Python عادي من غير أي مكتبة خارجية
(standard library بس)، وكل مشروع فيه كود + اختبارات + تقرير + طريقة تشغيل.

| # | المشروع | الخوارزمية | بنية البيانات | التعقيد | الاختبارات |
|---|---------|------------|----------------|---------|-------------|
| 1 | Cairo Metro Route Finder | Dijkstra | Graph + priority queue (heapq) | O((V + E) log V) | 15 |
| 2 | Word Ladder | BFS (و bidirectional BFS للمقارنة) | Graph + wildcard buckets + queue | O(V + E) | 15 |
| 3 | Running Median | Two heaps | max-heap + min-heap | إدخال O(log n)، وسيط O(1) | 12 |

**المجموع: 42 اختبار، كلهم ناجحين.**

---

## 2. هيكل المجلدات

```
algorithms-mini-projects-2/
├── README.md                      <- الملف ده
├── run_all_tests.py               <- يشغّل اختبارات المشاريع الثلاثة مرة واحدة
├── screenshots/                   <- صور من التشغيل الفعلي
├── 01_cairo_metro_route_finder/
│   ├── main.py                    <- واجهة الأوامر (demo)
│   ├── metro.py                   <- الجراف + Dijkstra
│   ├── data/metro_cairo.json      <- بيانات الخطوط والمحطات
│   ├── tests/test_metro.py
│   ├── README.md
│   └── REPORT.md                  <- التقرير: الطريقة، التعقيد، النتائج المقاسة
├── 02_word_ladder/
│   ├── main.py
│   ├── word_ladder.py
│   ├── data/words5_common.txt     <- قاموس 3,088 كلمة
│   ├── data/words5_full.txt       <- قاموس 15,921 كلمة
│   ├── tests/test_word_ladder.py
│   ├── README.md
│   └── REPORT.md
└── 03_running_median/
    ├── main.py
    ├── running_median.py
    ├── tests/test_running_median.py
    ├── README.md
    └── REPORT.md
```

---

## 3. التشغيل

محتاج Python 3.8 أو أحدث بس. مفيش `pip install` ومفيش إنترنت.

```bash
# المشروع الأول: أقصر طريق في مترو القاهرة
cd 01_cairo_metro_route_finder
python main.py Helwan "Adly Mansour"
python main.py --list
python main.py --demo

# المشروع الثاني: Word Ladder
cd ../02_word_ladder
python main.py paper stone
python main.py --benchmark
python main.py --full paper stone        # على القاموس الكبير (15,921 كلمة)

# المشروع الثالث: الوسيط الجاري
cd ../03_running_median
python main.py 5 3 8 1 9
python main.py --demo
python main.py --benchmark 10000 50000 100000
```

على ويندوز استخدم `python` أو `py` مكان `python3`، والكلام نفسه.

### تشغيل كل الاختبارات مرة واحدة

```bash
python run_all_tests.py
```

---

## 4. صور من التشغيل

| المشروع | الصورة |
|---------|--------|
| أقصر طريق مترو | ![metro](screenshots/01-metro-route.png) |
| Word Ladder | ![ladder](screenshots/02-word-ladder.png) |
| الوسيط الجاري | ![median](screenshots/03-running-median.png) |
| الاختبارات | ![tests](screenshots/04-all-tests.png) |

الصور دي من تشغيل حقيقي للأوامر اللي فوق، والناتج اللي فيها هو ناتج البرامج فعلًا.

---

## 5. English summary

Three mini projects, each in its own folder, written with the Python standard
library only, each with a CLI demo, a test suite and a report:

1. **Cairo Metro Route Finder** - the Cairo Metro (lines 1, 2 and 3, 84 stations)
   modelled as a weighted graph. A state is `(station, line)`, riding one stop
   costs 2 minutes and changing line costs 4, so Dijkstra returns the fastest
   route and a 0-1 BFS returns the route with the fewest stations. All 6,972
   ordered station pairs are solved and checked; the longest trip in the network
   is Helwan - Adly Mansour at 39 stations, one change, 80 minutes.
2. **Word Ladder** - shortest chain between two words that differ by one letter
   per step, solved with BFS over a wildcard index, plus a bidirectional BFS that
   reaches the same ladder length while visiting roughly 3x fewer words.
3. **Running Median** - the median after every number of a stream, kept in two
   heaps in O(log n) per insert and O(1) per query, verified against
   `statistics.median` and against a re-sorting reference.

Total: 42 unit tests, all passing (`python run_all_tests.py`).

---

## 6. ملاحظات على البيانات

- بيانات محطات المترو (الترتيب وأسماء المحطات) مأخوذة من صفحات ويكيبيديا للخطوط
  الثلاثة، وأوقات السفر **تقديرية** (2 دقيقة بين كل محطتين، 4 دقايق لتغيير الخط)
  لأن الجدول الرسمي مش منشور. التفاصيل في `01_cairo_metro_route_finder/REPORT.md`.
- قاموس الكلمات من قائمة كلمات إنجليزي شائعة (25,322 كلمة، منها 3,088 كلمة
  من 5 حروف) وقائمة كبيرة مفتوحة (15,921 كلمة من 5 حروف). المصادر في
  `02_word_ladder/data/README.md`.
- كل الأرقام المقاسة في التقارير اتقاست على Python 3.10، والمعالج هنا
  AMD EPYC 9655. أي جهاز تاني هيطلع أرقام مختلفة شوية، لكن الفروق النسبية
  بين الخوارزميات هي هي.
