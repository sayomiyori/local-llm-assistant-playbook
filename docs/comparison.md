# Which pocket chart costs less?

“Compare P7 and R3. What about the South counter?” Both names are positive requests. A search form with space for one name can lose the second one. Keep an ordered pair of editions and look up each price again when the reader changes counters.

Run `python -B tools/comparison.py` from the repository root. The [example](../tools/comparison.py) starts after the reader has identified the editions. It uses fictional offers and whole credits. No model or network is needed.

| Reader asks for | P7 | R3 | Result |
| --- | ---: | ---: | --- |
| One copy at North | 8 | 10 | P7 saves 2 |
| One copy at South | 7 | 6 | R3 saves 1 |
| Two copies at South | 14 | 12 | R3 saves 2 |
| Three copies at South | 21 | Only two available | Pause the comparison |
| Two copies after a price update | 14 | 14 | Equal |

The columns stay in the original order, so “the second one” still means R3. The last row uses a new price list with the same editions. A new printing under the old code requires a fresh choice. Run `python -B -m unittest test_comparison` to check all 720 permutations of the six offers and the other cases.

## Как повторить по-русски

«Сравни карманные карты P7 и R3. А в южном магазине?» Оба кода обозначают то, что хочет увидеть покупатель. Если в поиске есть только одно поле для названия, второй код легко потерять. Сохрани обе карты в порядке запроса и отдельно проверь их в новом магазине.

Запусти `python -B tools/comparison.py` из корня проекта. На севере P7 дешевле на два кредита. На юге дешевле R3, и за два экземпляра экономия составит два кредита. При заказе трёх экземпляров сравнение остановится. В наличии только две R3. После обновления цен два экземпляра любой из карт стоят 14 кредитов.

Пример работает с вымышленными данными и уже определёнными изданиями. Разбор естественной речи в него не входит. [Тесты](../test_comparison.py) перебирают все перестановки шести предложений и проверяют, что другой тираж под тем же кодом нельзя подставить без уточнения.

## Which chart should I take?

P7 costs less at North and R3 costs less at South. The price table answers a cost question. To answer a question about a planned observation, give the assistant two extra facts tied to the exact spring printings. Both facts below are fictional test inputs.

| Edition | What the reader can check |
| --- | --- |
| P7, spring, pocket | One overview shows the whole route between three constellations. |
| R3, spring, pocket | An inset labels the individual stars in a small cluster. |

Try the following dialogue against the [same two editions](../tools/comparison.py).

1. “I need to lead a group between constellations.” Start with P7. The group can follow the whole route on one page. R3 has the more detailed cluster view.
2. “What if we stay at the cluster?” Start with R3. Its inset identifies the individual stars. The order of the two editions in the comparison stays the same.
3. “Which has bigger type?” Neither fact establishes type size. Ask for a sample page or a measurement.
4. “Which is cheaper at South?” Return to the price list. R3 costs one credit less for a single copy.

Now swap the prices. Only the cost answer should change. Replace the spring R3 with a different printing and check that the assistant withholds claims about the inset until the new edition has been checked. This is a manual dialogue exercise. The Python example checks price and availability only.

## Как объяснить выбор

Для учебной проверки добавь два вымышленных факта именно о весеннем тираже. На обзорной странице P7 целиком виден маршрут между тремя созвездиями. На отдельной схеме R3 подписаны звёзды внутри скопления.

Если группа идёт по маршруту, первой стоит показать P7. Участники смогут проследить весь путь на одной странице. Если группа остаётся у скопления и хочет найти отдельные звёзды, первой стоит показать R3 и объяснить пользу подписей. На вопрос о размере шрифта данных пока мало. Попроси образец страницы или замер.

Поменяй цены местами. Совет по задаче наблюдателей должен остаться прежним. Затем замени тираж R3. Прежде чем обещать подробную схему, проверь её в новом тираже. Это упражнение для ручной проверки разговора. Программа выше проверяет цены и доступность.

## Which printing did the editor check?

Run `python -B tools/printings.py`. The imaginary spring R3 shows star names in an inset, and its back cover has a symbol key. An editor checked both pages. Someone asks about the autumn printing. Even though the chart still says R3, the answer about names is unknown.

Next, the spring index contradicts the inset. Try entering the inset observation twice. The discrepancy remains, and the answer about the symbol key still holds. Changing the page that supplies an answer requires another review. The exercise compares an editor's observations in memory. It does not read the pages itself.

## Как проверить тираж

Запусти `python -B tools/printings.py`. У весенней R3 редактор сверил подписи на схеме и условные обозначения на обложке. Для осеннего тиража таких сведений нет. На вопрос о подписях в нём ответ пока неизвестен.

Теперь указатель весенней карты противоречит схеме. Даже если дважды записать наблюдение со схемы, расхождение останется. Сведения об условных обозначениях по-прежнему действуют. Замени страницу, с которой редактор брал сведения, и потребуется новая проверка. В примере редактор вводит наблюдения вручную.

`python -B -m unittest test_printings`

## What did the reader scan?

Imagine two copies of R3 on a desk. The spring cover reads `007`. The autumn cover reads `7`, and its shipping carton reads `007`. Keep the label type and the digits together. Converting the digits to a number would give both covers the same label.

Try `test_only_a_unique_cover_label_picks_the_edition`. A second scan of the same cover changes nothing. If an editor reports `007` on both covers, ask for the season before answering. Even a unique scan of the autumn copy leaves the question about star names open until someone checks that printing.

## Какую наклейку отсканировал читатель?

На обложке весенней R3 стоит `007`. На осенней обложке стоит `7`, а на коробке с осенним тиражом напечатано `007`. Чтобы различить издания, важно сохранить ведущие нули и знать, откуда взят код.

В тесте `test_only_a_unique_cover_label_picks_the_edition` повторное сканирование той же обложки ничего не меняет. Если код `007` обнаружится на обеих обложках, придётся уточнить сезон. Даже когда осенний тираж определён однозначно, наличие подписей звёзд в нём ещё предстоит проверить.

## What if the printed season disagrees?

Try `check_cover` with an autumn copy and a label assigned to spring. The editor should check the cover because the two sources conflict. Try the same copy with a label that only appears on a carton. There is no comparable scan yet. Ask for the cover label before drawing a conclusion.

## Что делать, если на обложке указан другой сезон?

Передай в `check_cover` осенний тираж и наклейку от весеннего. Редактору нужно разобраться, почему надпись и наклейка расходятся. Если же у читателя есть только код коробки, сравнивать пока нечего. Попроси его прочитать код с обложки.

### A corrected proof

The printer sends a new proof of the spring inset. It still lists named stars. Give that reading a new `revision` and replace the old reading on the shelf. The editor must check the revised inset before confirming the labels again. The untouched back cover keeps its approval.

### Повторная сверка

Типография прислала исправленный оттиск схемы. Звёзды по-прежнему подписаны. Укажи новую редакцию в поле `revision` и замени старое наблюдение. До повторной сверки схемы вопрос о подписях остаётся открытым. Редактор по-прежнему может подтвердить условные обозначения на обложке.

### Reading a blurred sticker

The reader sends a photo of a spring cover. The first character looks like a letter O. Run `check_cover` with `O07` when the index lists only `007`. Ask for a closer photo. Now give the autumn printing its own sticker, `O07`. The same reading points to a different season. Replacing the letter with a zero would hide that disagreement.

### Если наклейка плохо видна

Читатель прислал фото весеннего выпуска. Первый знак на наклейке похож на букву O. Передай в `check_cover` строку `O07`, когда в справочнике есть только `007`. Попроси снять наклейку крупнее. Теперь добавь осенний выпуск с кодом `O07`. Та же надпись указывает на другой сезон. Автоматическая замена буквы нулём скрыла бы расхождение.
