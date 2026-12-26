# Specs Appeal

[![Tests](https://github.com/abdallahmsoliman/specs-appeal/actions/workflows/tests.yml/badge.svg)](https://github.com/abdallahmsoliman/specs-appeal/actions/workflows/tests.yml)

**For people who want to buy a laptop, a phone or a car, and do not speak "specs".**

![The first page of Specs Appeal, with its questions](assets/home.png)

**Status:** Online. [Try it live](https://abdallahmsoliman.github.io/specs-appeal/)

**Built with:** JavaScript, HTML, CSS, Python

**My role:** This is my own project. I had the idea, designed it, built it and tested it.

Say what you need it for and how much you can pay. Specs Appeal shows the best ones for you, new or used, in Italy or in Egypt, and explains every part in simple words.

## What you can do

- Choose a laptop, a phone or a car, in euro or in Egyptian pounds
- Say what you need: study, games, engineering, a family, a long way
- See what is good, and what is not
- Read what the parts mean, in simple words
- Compare up to three, side by side
- See where every price comes from, and on which day
- See when a price is old
- Use it in English or in Arabic

## Start it

[Open it online](https://abdallahmsoliman.github.io/specs-appeal/), or download the project and open `code/index.html` in your browser. You need nothing else.

![Cars for the needs of the user](assets/cars.png)

## Built on

This project stands on open work. Thank you to the people who made it.

- [Perfume Finder](https://github.com/ahmedmetered/perfume-finder) by Ahmed Metered (MIT licence): the idea to ask simple questions first and then to rank. The code, the marks and the design here are new.
- The open product lists of four shops: Yeppon in Italy, and CompuMarts, Kimo Store and Dream 2000 in Egypt. The prices of the cars come from alVolante, Dastechno and ContactCars. Every price has its source and its day.

The idea, the design and the rest of the code are mine.

## How I checked it

23 automatic tests pass. They check how the shop lists are read, that every product has a price with a source, that nothing is over the budget, and that the needs change the order.

To run the tests yourself:

```
cd code
pip install pytest
pytest
node --test
```

## What is missing

I did not test the products. The marks come from the parts, and the marks for cars are my own estimates. There are 1,073 products. The parts are read from the text of the shop, so one can be wrong. The prices for cars are added by hand.

<details>
<summary><b>More details</b></summary>

### How it works

- `collect.py` reads the four shops, and joins them with the prices in `data/by_hand.json`.
- `engine.js` gives every product marks from 0 to 10, with the same rules for all. Your needs decide which marks count most. A good price helps a little.
- A laptop or phone price is old after 30 days, and a car price after 60. Old prices are marked and go down in the list.
- Nobody pays to be higher, and there are no adverts.

### Get new prices

```
cd code
python collect.py
```

To add a product by hand, open `code/data/by_hand.json` and write the price, the source and the day.

### Files

| Path | Contents |
|---|---|
| `code/index.html`, `code/style.css`, `code/app.js` | the page |
| `code/engine.js` | the marks, the order and the simple words |
| `code/language.js`, `code/arabic.js` | the Arabic version |
| `code/collect.py` | collects the products |
| `code/data.js` | the collected products |
| `code/data/by_hand.json` | prices added by hand, with source and day |
| `code/tests/` | tests |

</details>

<div dir="rtl">

## بالعربية

قل لماذا تحتاجه وكم يمكنك أن تدفع. يعرض Specs Appeal الأفضل لك، ويشرح كل جزء بكلمات بسيطة.

- اختر لابتوبًا أو هاتفًا أو سيارة، باليورو أو بالجنيه المصري
- قل ماذا تحتاج: دراسة أو ألعاب أو هندسة أو عائلة
- اعرف ما الجيد وما ليس جيدًا
- قارن حتى ثلاثة جنبًا إلى جنب
- اعرف من أين يأتي كل سعر وفي أي يوم
- اعرف متى يكون السعر قديمًا
- استخدمه بالإنجليزية أو بالعربية

</div>

## License

The code is MIT, see [LICENSE](LICENSE). Names and brands belong to their owners. This project is not connected to any shop or brand.

Made by [Abdallah Soliman](https://abdallahmsoliman.github.io/) · [LinkedIn](https://www.linkedin.com/in/abdallah392)
