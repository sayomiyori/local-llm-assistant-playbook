# Which edition did the buyer choose?

A shop sells two prints of a star chart. The buyer selects the second item at North and asks whether they can pick up **two copies of the same print** at South.

| What the buyer saw | First | Second |
| --- | --- | --- |
| North | W2, wall chart, 6 credits | P7, pocket chart, 8 credits |
| South | P7, pocket chart, 7 credits | W2, wall chart, 9 credits |

Selecting the second row twice sends the buyer to South for a wall chart. Both inventory records are real within the example. Only P7 answers the question.

## Run the replay

From the repository root, use Python and the standard library. The clock, offers and shop names are fictional. You can run this offline.

```sh
python -B tools/pickup.py --case reordered
python -B tools/pickup.py
python -B -m unittest test_pickup
```

The first command prints the list order, the result of reusing the rank and the checked answer.

```text
North: W2 P7 | select #2, two copies | South: P7 W2
Selecting #2 again at South would give W2
reordered available P7 South stock=3 unit=7
```

> South has three pocket charts at seven credits each. You can pick up both there.

The count stays at two when the location changes. The stock and price come from South. A pickup question alone gives the shop no instruction to set aside copies.

## How to remember a choice

1. Save the list in the order the buyer saw it. If the interface sorts or removes rows, use the displayed order when resolving “second.”
2. [Resolve the rank once](../tools/pickup.py). Keep the edition, requested count and expiry together. A question about the binding can use the same choice without replacing it with a new search.
3. When the location changes, look up the edition in the current inventory for that location. Check the code, printing and format before quoting availability.
4. If the buyer changes the format, resolve a fresh edition. If the original choice has expired, ask which print they mean. A separately opened product page needs its own lookup.

## Seven cases

| Case | Decision | What the buyer needs to know |
| --- | --- | --- |
| original | short | North has one pocket chart. They asked for two. |
| reordered | available | South has three at seven credits each. |
| sold-out | sold-out | The pocket chart is out of stock, even though eight wall charts are available. |
| missing | missing | The inventory has no matching row. Availability is unknown. |
| reissued | changed | The code now points to the autumn printing. Check which printing they want. |
| duplicate | ambiguous | Two rows share the code. Having stock in only one row cannot resolve the conflict. |
| boundary | expired | The choice expires at virtual second 60. Ask the buyer to select it again. |

[The tests](../test_pickup.py) also try all 24 orders of the four location records, a return to the first location, a price change, invalid quantities and the two sides of the time limit. There is no model score in this exercise. It tests the step between understanding the buyer's request and writing the reply.

## Open a saved link later

The link remembers the pocket edition P7 and the South counter. The earlier order of the list, quantity, price, stock and conversation stay behind. This example starts with an already resolved link. It tests the choice of a form control.

Run `python -B tools/pickup.py --reopen`. Since the conversation, the shop has changed the price from seven to ten credits and sold one of its three copies. Its page uses local option 41 for P7.

```text
updated option=41
old-price manual
old-stock manual
wrong-shop manual
two-controls manual
no-page manual
```

In the first case, the current inventory and the page agree on the new price and the two remaining copies. The program can display the selected option. In the next two cases the page shows one old value. The buyer needs a fresh check. A missing page, a different pickup point or two possible controls also leave the form untouched.

## Как повторить по-русски

> Мне вторую карту, две штуки. А в «Южном» такие есть?

Покупатель видел карманную карту P7 второй в северном магазине. В южном она стоит первой. Если заново взять вторую строку, получится настенная карта W2. В результате команды `python -B tools/pickup.py --case reordered` должна остаться P7.

> В «Южном» три карманные карты. Обе можно забрать там.

Повторите команду с `--case sold-out`, затем с `--case missing`. В первом случае магазин сообщил нулевой остаток. Во втором нет записи, по которой можно проверить наличие. Это две разные причины и две разные подсказки для покупателя.

Для проверки сохранённой ссылки выполните `python -B tools/pickup.py --reopen`. После разговора цена изменилась и один экземпляр купили. Программа выберет вариант 41 только при совпадении свежей записи с формой магазина. В остальных пяти примерах потребуется ручная проверка. Заказ при открытии ссылки не создаётся.

[Review the wording](customer-voice.md) · [Handle a late reply](selection.md) · [Resolve references when evidence changes](refresh.md)
