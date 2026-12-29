# One budget for two field sets

A buyer picks P7, the pocket star chart. They rule out the wall edition W2. They have 15.01 credits and need a cover for field use. One set costs 8.65 at North.

“Make that two.”

The quantity is clear. The spending limit could apply to each set or to both. The assistant asks one question before quoting. The buyer says it covers both sets.

## Replay the conversation

Run the following commands at the repository root with Python and the standard library.

```sh
python -B tools/buyer.py
python -B -m unittest test_buyer
```

| Buyer update | What the application can safely conclude |
| --- | --- |
| “Two copies” | Ask which amount the limit covers. |
| “15.01 for both” | North only has one P7. The wall chart stays excluded. |
| “Try South” | Two P7s cost 14.00. Two covers cost 1.02. The order exceeds the limit by 0.01. |
| “I have covers” | Keep both P7s. The total drops to 14.00. |
| “What if I keep the covers and pay 15.02?” | Both complete sets fit exactly. |
| “Exclude P7 too” | Ask the buyer to resolve the conflict with the selected edition. |
| “Is it still available?” at the expiry boundary | Require a fresh choice. Editing the budget cannot renew a stock confirmation. |

The last four updates are separate branches. Each starts from the relevant earlier plan. The eight lines of output are checked by [the tests](../test_buyer.py).

## What the application remembers

[Plan](../tools/buyer.py) holds the buyer's selection, counter, use, ownership, exclusions and spending limit. The earlier [pickup example](pickup.md) supplies the chosen edition and its expiry. Each update creates a new plan. The application reads stock and prices again before quoting.

The example assumes that every outdoor set needs one cover. The ownership flag means the buyer has enough covers for all copies. A shop that allows partial ownership should track the quantity already owned. All money in the calculation uses integer hundredths of a credit. The shop records in the earlier example use whole credits, so the conversion happens once when pricing the charts.

This is a deterministic check after language interpretation. A UI, a parser or a model can propose the updates. The example uses explicit calls to make every decision reproducible. It has no network access, order submission or persistent buyer profile.

## Как повторить по-русски

Покупатель выбрал карманную карту P7. Настенная W2 ему не подходит. Для выезда нужен защитный чехол. Сначала покупатель называет бюджет 15,01 кредита, а затем просит два экземпляра. Достаточно спросить «Это сумма за один комплект или за оба?».

Запусти `python -B tools/buyer.py`. В вымышленном магазине North есть одна карта P7. В South есть обе. Там две карты стоят 14,00 кредита, а два чехла ещё 1,02. При общем бюджете 15,01 кредита не хватает 0,01. Если у покупателя уже есть оба чехла, к оплате остаётся 14,00. Если он хочет купить всё вместе и меняет лимит на 15,02, комплект помещается в бюджет.

Для проверки запусти `python -B -m unittest test_buyer`. В тестах можно поменять цену, остаток или издание между репликами. Срок подтверждения выбора проверяется отдельно. Если срок истёк, одного изменения бюджета недостаточно для повторного подтверждения.

В примере есть готовые изменения условий. Распознавание свободной речи здесь не проверяется. Все товары и магазины вымышлены.
