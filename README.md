# Specs Appeal

[![Tests](https://github.com/EdroSoli/specs-appeal/actions/workflows/tests.yml/badge.svg)](https://github.com/EdroSoli/specs-appeal/actions/workflows/tests.yml)

**For people who want to buy a laptop, a phone or a car, and do not speak "specs".**

![The first page of Specs Appeal, with its questions](assets/home.png)

**Status:** Online. [Try it live](https://edrosoli.github.io/specs-appeal/)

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

## Start it

[Open it online](https://edrosoli.github.io/specs-appeal/), or download the project and open `code/index.html` in your browser. You need nothing else.

![Cars for the needs of the user](assets/cars.png)

## Built on

This project stands on open work. Thank you to the people who made it.

- [Perfume Finder](https://github.com/ahmedmetered/perfume-finder) by Ahmed Metered (MIT licence): the idea to ask simple questions first and then to rank. The code, the marks and the design here are new.
- The public price lists of two shops in Egypt, Compumarts and Kimostore, and news sites for Italy and for cars. Every price has its source.

The idea, the design and the rest of the code are mine.

## How I checked it

19 automatic tests pass. They check how the shop lists are read, that every product has a price with a source, that nothing is over the budget, and that the needs change the order.

To run the tests yourself:

```
cd code
pip install pytest
pytest
node --test
```

## What is missing

I did not test the products. The marks come from the parts, and the marks for cars are my own estimates. There are 280 products, so many good ones are not here. The prices for Italy and for cars are added by hand.

<details>
<summary><b>More details</b></summary>

### How it works

- `collect.py` reads the two shops in Egypt, and joins them with the prices in `data/by_hand.json`.
- `engine.js` gives every product marks from 0 to 10, with the same rules for all. Your needs decide which marks count most. A good price helps a little.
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
| `code/collect.py` | collects the products |
| `code/data.js` | the collected products |
| `code/data/by_hand.json` | prices added by hand, with source and day |
| `code/tests/` | tests |

</details>

## License

The code is MIT, see [LICENSE](LICENSE). Names and brands belong to their owners. This project is not connected to any shop or brand.

Made by [Abdallah Soliman](https://edrosoli.github.io/) · [LinkedIn](https://www.linkedin.com/in/abdallah392)
