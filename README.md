<p align="center">
  <img src="docs/readme/banner.jpg" alt="ECHO" width="100%">
</p>

<p align="center">
  <b>Мобильный рогалик-выживач в стиле VHS.</b><br>
  Ночная смена в кинотеатре: каждый дубль записывается на плёнку — и в следующем дерётся рядом с тобой.
</p>

<p align="center">
  <a href="https://github.com/nekopunk44/Echo/releases/download/latest/echo.apk"><img src="https://img.shields.io/badge/%D0%A1%D0%BA%D0%B0%D1%87%D0%B0%D1%82%D1%8C-APK-ff2e88?style=for-the-badge&logo=android&logoColor=white" alt="Скачать APK"></a>
</p>
<p align="center">
  <a href="https://github.com/nekopunk44/Echo/actions/workflows/ci.yml"><img src="https://github.com/nekopunk44/Echo/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Godot-4.7-478cbf?logo=godotengine&logoColor=white" alt="Godot 4.7">
  <img src="https://img.shields.io/badge/GDScript-1a0b2e?logo=godotengine&logoColor=00f0ff" alt="GDScript">
  <img src="https://img.shields.io/badge/Android-portrait-3ddc84?logo=android&logoColor=white" alt="Android">
</p>

---

## Как это играется

<table>
  <tr>
    <td width="50%"><b>Дубль — 30 секунд</b><br>Выживи в толпе, собери осколки опыта, выбери плёнку-улучшение из трёх карточек.</td>
    <td width="50%"><b>Эхо</b><br>Пять прошлых дублей повторяют твой путь и стреляют вместе с тобой. Удар одновременно с копией — урон ×2.</td>
  </tr>
  <tr>
    <td><b>Перемотка</b><br>Погиб — жетон отматывает 5 секунд назад. Нет жетона — Цензор отрежет дубль ножницами.</td>
    <td><b>Монтаж</b><br>Два оружия третьего уровня сливаются в одно, заметно сильнее.</td>
  </tr>
  <tr>
    <td><b>Огонь и «Фокус»</b><br>Стартовое оружие бьёт, пока зажата кнопка; «Фокус» на 2 секунды замедляет мир.</td>
    <td><b>Кампания</b><br>12 дублей, 4 жанра кассет, Цензор в каждом третьем дубле. Не успел его одолеть — он начнёт сжимать кадр. После финала — бесконечный режим.</td>
  </tr>
</table>

## Экраны

<table>
  <tr>
    <td align="center"><img src="docs/readme/screen_menu.jpg" width="230"><br><sub>Проекционная — главное меню</sub></td>
    <td align="center"><img src="docs/readme/screen_select.jpg" width="230"><br><sub>Рабочее место героя</sub></td>
    <td align="center"><img src="docs/readme/screen_combat.jpg" width="230"><br><sub>Бой</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/readme/screen_pick.jpg" width="230"><br><sub>Выбор плёнки</sub></td>
    <td align="center"><img src="docs/readme/screen_death.jpg" width="230"><br><sub>Обрыв плёнки</sub></td>
    <td align="center"><img src="docs/readme/screen_cut.jpg" width="230"><br><sub>«Заново»: Цензор режет дубль</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/readme/screen_finale.jpg" width="230"><br><sub>Финал «СНЯТО!»</sub></td>
    <td align="center"><img src="docs/readme/screen_shelf.jpg" width="230"><br><sub>Полка кассет</sub></td>
    <td align="center"><img src="docs/readme/screen_settings.jpg" width="230"><br><sub>Настройки</sub></td>
  </tr>
</table>

## Четыре жанра кассет

<table>
  <tr>
    <td align="center"><img src="docs/readme/biome_horror.jpg" width="190"><br><b>Ужасы</b><br><sub>Маньяк, Призрак, Тень-прыгун, Кукла</sub></td>
    <td align="center"><img src="docs/readme/biome_action.jpg" width="190"><br><b>Боевик</b><br><sub>Дрон, Наёмник, Гранатомётчик, Байкер</sub></td>
    <td align="center"><img src="docs/readme/biome_western.jpg" width="190"><br><b>Вестерн</b><br><sub>Бандит, Дуэлянт, Перекати-поле</sub></td>
    <td align="center"><img src="docs/readme/biome_cyber.jpg" width="190"><br><b>Киберпанк</b><br><sub>Робот, Сканер, Хакер</sub></td>
  </tr>
</table>

## Враги

<p align="center"><img src="docs/readme/enemies.jpg" width="100%"></p>

Стоять на месте нельзя: Гранатомётчик бросает гранаты туда, где ты стоишь, Дуэлянт целится и стреляет, Сканер ставит метку для удара, Байкер и Тень-прыгун бросаются рывками. Последний — **Цензор**, босс каждого третьего дубля.

## Герои

<p align="center"><img src="docs/readme/heroes.jpg" width="100%"></p>

| Герой | Стартовое оружие | Черта |
| --- | --- | --- |
| Клерк | Кассета-бумеранг | +1 переброс карточек за забег |
| Курьер | Бейсбольная бита | скорость +10% |
| Охранник | Фонарь | +1 защитный удар |
| Киномеханик | Пульт | скорострельность +10% |
| Продавец попкорна | Попкорн-пушка | размер оружия +15% |
| Кинокритик | Ценники | метки держатся на 30% дольше |

## Управление

| | Телефон | ПК |
| --- | --- | --- |
| Движение | плавающий стик | WASD / стрелки |
| Огонь | круглая кнопка справа (держать) | пробел |
| «Фокус» | кнопка рядом с огнём | `F` |
| Пауза | кнопка вверху / «Назад» | `Esc` |

---

<details>
<summary><b>Для разработчика</b></summary>

**Запуск:** открыть папку в Godot 4.7 и нажать F5.

**Папки**

```
main.gd, main.tscn   вход
core/     автозагрузки и системы забега: звук, настройки, запись дублей, реклама, откат, «Фокус», камера
actors/   герой, копии, враги и их атаки, осколки опыта
weapons/  оружие и плёнки: данные, сборка, выстрелы
fx/       эффекты, VHS-шейдер, пол биомов, заставка, «заново», финал
ui/       HUD, экраны, кнопки
menu3d/   3D-сцены меню
assets/   спрайты, звуки, шрифты, пол биомов
tools/    Blender-модели меню, синтез звуков, подготовка арта, иконка и заставка
tests/    дымовой прогон и снимки экранов
```

Подробная карта кода и правила — в [CLAUDE.md](CLAUDE.md).

**Проверки** (то же гоняет CI на каждый push):

```bash
gdformat --check --line-length 120 . && gdlint .
godot --headless --path . --import
godot --headless --fixed-fps 60 --path . res://tests/smoke.tscn          # SMOKE OK
godot --path . --resolution 450x975 res://tests/shots.tscn -- <папка>    # снимки экранов
```

После зелёного прогона на `main` APK выкладывается в выпуск [latest](https://github.com/nekopunk44/Echo/releases/tag/latest).

</details>

<details>
<summary><b>Отладочные клавиши</b> (только отладочная сборка)</summary>

| Клавиша | Что делает |
| --- | --- |
| `1`–`6` | забег за героя |
| `G` | следующий жанр кассеты |
| `B` | вызвать Цензора |
| `X` | опыт до следующего уровня |
| `T` | закончить дубль |
| `M` | проверить «Монтаж» |
| `K` / `L` | погибнуть / получить жетон |
| `R` | переброс за рекламу на выборе плёнки |

</details>

<p align="center"><sub>Шрифты Exo 2 и Press Start 2P — SIL Open Font License 1.1 (лицензии в <code>assets/fonts</code>).</sub></p>
