# How do I make a shopping assistant sound natural?

A reader asks, “Can I pick up two copies of the pocket star chart at North?” The catalogue confirms that North has one copy and South has three.

> North has one. You can pick up both at South.

The shopper has enough information to choose a stop. “Let me check the inventory at each location” would make them wait for an answer the application already has.

This is a fictional example for a writing exercise. It is separate from the [observation benchmark](method.md).

## Decide what the reply needs to do

1. **If the answer is known, lead with it.** Keep details that could change the decision, such as a pickup location, quantity or unit. Omit internal search steps.
2. **If a detail is missing, test the question before asking it.** Write two plausible answers and the next step for each. If both lead to the same action, drop the question. If the buyer is new to the subject, ask how they will use the item. [Research on use-based questions](https://research.google/pubs/soliciting-user-preferences-in-conversational-recommender-systems-via-usage-related-questions/)
3. **If the buyer corrects one detail, keep the others.** Acknowledge the change briefly when it lets the buyer catch a mistake. Recheck any result that depended on the old choice. [Confirmation guidance](https://developers.google.com/assistant/conversation-design/confirmations) · [Local example of a late result](selection.md)
4. **If an action is unavailable, say what the buyer can do.** A contact link lets the buyer reach the shop. Only a successful reservation can support “I reserved it.”

## Try the same exchange in Russian

The shop sells a pocket chart for outdoor use and a wall chart for classrooms. Assume the assistant can check the catalogue and display a telephone number. It cannot reserve copies.

[Run the pickup example](pickup.md) to check which print the buyer meant when the two shops display their charts in a different order.

| Покупатель | Ответ покупателю | Что проверяет редактор |
| --- | --- | --- |
| Хочу карту звёздного неба. Какую взять? | Вы будете брать её с собой на наблюдения или повесите на стену? | Вопрос различает два товара. Знать формат листа заранее не нужно. |
| Буду брать с собой. Нужны две. Есть в «Северном»? | В «Северном» осталась одна карманная карта. В «Южном» можно забрать обе. | Сначала ответ о выбранном магазине. Указано, где есть нужное количество. |
| Тогда одну, в «Северном». | Да, там как раз одна. | Сохранилась карманная версия. Новых вопросов нет. |
| Отложишь до вечера? | Я не могу отложить карту в чате. Позвоните в «Северный» и попросите оставить её до вечера. | Нет обещания, что товар уже отложен. |

Only the two dialogue columns belong in a reviewed conversation. Keep headings, internal instructions, checks and answer keys out of the text sent to the buyer. Check which phrases are supplied by the UI and by deterministic code before changing a model prompt.

### Короткая инструкция для редактора ответов

> Говори от своего имени. Если результат уже известен, начни с него. Если без уточнения можно ошибиться, задай один понятный вопрос и дождись ответа. Учитывай то, что покупатель уже сказал или исправил. Покажи, что ему сейчас доступно. Не обещай действие, которое система не может выполнить.

First-person singular is a style choice for this example. «Ищу» fits an active search. «Посмотрю» fits a search the assistant can actually perform next. «Подберу» fits an offer to help. Repeating any of these in every turn makes a script easy to hear. [Google’s guide to questions](https://developers.google.com/assistant/conversation-design/questions) explains how to leave room for the reply.

## Check facts and voice separately

Give a reviewer the current catalogue facts and the conversation up to the last user message. Present two candidate replies in shuffled order without naming their authors.

- Reject either reply if it changes the product, invents availability or claims an action without confirmation.
- Read the remaining replies aloud. Ask which one the reviewer would send verbatim. Allow “both” and “neither.”
- Record the exact phrase the reviewer would change. Try their edit on a second case where the answer is unknown. A warmer sentence can still overpromise.
- Keep the review notes separate. Before using approved examples for training, [check for repeated evaluation questions](dialogue-split.md).

A language preference needs a human judgement. Passing a phrase check alone cannot establish that the reply sounds natural.
