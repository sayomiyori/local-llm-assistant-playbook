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
