// What the shelves hold. Brands are made up. One line each:
// key  shape  width height depth (cm)  how many on top of each other  shine 0-9 | style ground letters accent | brand | title | small print | picture (paint.js)
// GROW: what lies loose, with its skin in paint.js; the size comes from the shape.  [key, shape, distance between two (m), shine 0-9, price card, price]
export const GROW = `redapple apple .074 7|gala apple .073 6|green apple .074 7|yellowapple appleTall .073 6|orange orange .076 4|mandarin orange .060 4|grapefruit orange .096 4|lemon lemon .066 5|lime lemon .054 6|pear pear .072 4|peach peach .072 1|nectarine peach .068 6|mango mango .086 5|avocado avocado .070 3|melon melon .160 1|honeydew melon .160 3|watermelon watermelon .235 5|pineapple pineapple .118 3|banana banana .15 3|redgrape grapes .10 5|greengrape grapes .10 5|tomato tomato .078 8|roma tomato .060 8|redpepper pepper .078 9|greenpepper pepper .078 9|yellowpepper pepper .078 9|potato potato .074 1|redpotato potato .068 2|sweetpotato sweetpotato .064 1|onion onion .074 4|redonion onion .074 5|garlic garlic .052 2|broccoli broccoli .125 1|cauliflower cauliflower .155 1|lettuce lettuce .150 3|romaine romaine .105 3|kale kale .12 2|cabbage cabbage .165 3|redcabbage cabbage .16 4|carrots carrots .13 3|cucumber cucumber .042 6|zucchini zucchini .050 6|eggplant eggplant .094 9|corn corn .054 3|squash squash .105 2|celery celery .085 3|mushroom mushroom .047 1|strawberry berry .034 6|blueberry berry .02 2
loaf loaf .145 2|ryeloaf loaf .145 1|baguette baguette .07 2|round round .19 1|bun bun .095 3|croissant croissant .12 4|donut donut .092 6|chocdonut donut .092 6|muffin muffin .088 2|cake cake .29 4|choccake cake .29 5|pie pie .24 3|chicken chicken .16 7|salami log .11 4|ham log .11 5|cheese log .11 3|playball playball .22 6|teddy teddy .2 0|plant plant .22 1|bouquet bouquet .18 1|cart cart .6 6|plum apple .062 5|beet onion .078 2|trout fish .11 7|salmonside fillet .12 6|whitefish fillet .12 5|steakraw steak .13 5|chopraw steak .13 4|mince mince .16 4|links links .13 5`.split(/[|\n]/).map(s => { const [k, g, d, w] = s.split(' '); return { k, g, d: +d, w: +w / 9 }; });
export const PACK = `
loops box 20 30 7 1 2 | top #f4b51e #7a3a12 #fff | Sunup Mills | Honey Rings | toasted oat rings | bowl:loops
flakes box 20 31 7 1 2 | top #fbe9bd #8a4a12 #c9772a | Sunup Mills | Corn Flakes | crisp golden corn | bowl:flakes
berrycereal box 20 30 7 1 2 | burst #7a2c8f #fff #ffd23f | Hopscotch | Berry Pops | with real fruit | bowl:pops
bran box 19 29 7 1 2 | band #6b3f22 #fff #e8c98d | Mill & Field | Raisin Bran | high fibre | bowl:flakes
chococereal box 20 30 7 1 2 | burst #3b2114 #ffd98a #f08a24 | Hopscotch | Choco Stars | crunchy cocoa | bowl:stars
granola bag 17 24 8 1 3 | craft #cfb08a #3b2a1b #4d7a35 | Oak Lane | Granola | maple & pecan | bowl:granola
oats cyl 13 24 13 1 2 | band #1f3f7a #fff #d9b46a | Water Wheel | Large Oats | 100% whole grain | wheat
oatmeal box 19 14 9 2 2 | band #c4532b #fff #ffe0a8 | Water Wheel | Instant Oatmeal | apple cinnamon | redapple
tomatosoup can 6.8 10 6.8 2 6 | soup #cf5b22 #fff #f3d9a4 | Ladle | Tomato | condensed soup | tomato
chickensoup can 6.8 10 6.8 2 6 | soup #2f7f86 #fff #fff | Ladle | Chicken Noodle | condensed soup | bowl:noodle
mushroomsoup can 6.8 10 6.8 2 6 | soup #8a6f52 #fff #f0e3c8 | Ladle | Cream of Mushroom | condensed soup | mushroom
beans can 7.4 11 7.4 2 6 | band #0e6c74 #fff #f28c28 | Slow Pot | Baked Beans | in maple sauce | bowl:beans
kidneybeans can 7.4 11 7.4 2 6 | oval #7f1d2b #fff #e9c46a | Tres Patos | Red Kidney Beans | no salt added | bowl:kidney
chickpeas can 7.4 11 7.4 2 6 | oval #d8a648 #4a2b10 #fff | Tres Patos | Chick Peas | ready to eat | bowl:beans
cannedcorn can 7.4 11 7.4 2 6 | band #1d7a3e #fff #ffd84d | Long Lane | Sweet Corn | picked at its best | corn
peas can 7.4 11 7.4 2 6 | band #fff #1d7a3e #1d7a3e | Long Lane | Green Peas | tender | bowl:peas
dicedtomato can 9.8 11.6 9.8 2 6 | band #b8241f #fff #1f6b36 | Nonna Says | Diced Tomatoes | with herbs | heap:tomato
wholetomato can 9.8 11.6 9.8 2 6 | oval #f4ead2 #9c1c1c #2f7d3a | Nonna Says | Whole Tomatoes | product of Italy | heap:roma
tuna can 8.4 4.2 8.4 3 6 | plain #1e5fa8 #fff #ffd23f | Tin Boat | Flaked Tuna | in water | fish
salmon can 8.4 5 8.4 3 6 | plain #d6603f #fff #fff | Tin Boat | Pink Salmon | wild | fish
coconutmilk can 7.4 11 7.4 2 6 | band #f6f6f2 #1b6b5a #1b6b5a | Paper Kite | Coconut Milk | premium | palm
cannedpeach can 9.8 11.6 9.8 1 6 | band #ef8e3b #fff #b3261e | Long Lane | Sliced Peaches | in light syrup | peach
pineapplecan can 8.4 11 8.4 2 6 | band #fbd437 #1d6b33 #1d6b33 | Yellow Door | Pineapple Rings | in juice | pineapple
spaghetti box 7 27 4 1 2 | window #14407c #fff #e4b34c | Nonna Says | Spaghetti | no. 5 | pasta:long
penne bag 15 22 7 1 5 | window #1a5fa3 #fff #e4b34c | Nonna Says | Penne | bronze cut | pasta:penne
fusilli bag 15 22 7 1 5 | window #a3262a #fff #e4b34c | Nonna Says | Fusilli | bronze cut | pasta:fusilli
lasagna box 12 24 6 1 2 | window #1f7a45 #fff #e4b34c | Nonna Says | Lasagna | oven ready | pasta:flat
macncheese box 9 18 4 1 2 | burst #b9541c #ffe8b0 #7a2c12 | Porch Light | Mac & Cheese | dinner | bowl:mac
rice bag 20 28 9 1 3 | oval #f7f3e6 #8c1f1f #1d6b33 | Paper Kite | Jasmine Rice | long grain 2 kg | bowl:rice
bigrice sack 34 50 13 1 1 | oval #fff #1b5e36 #c4362b | Paper Kite | Basmati | 8 kg | bowl:rice
pastasauce jar 8.8 16 8.8 1 7 | jar #a3211b #fff #f1e0b8 | Nonna Says | Tomato & Basil | pasta sauce | tomato
alfredo jar 8.8 16 8.8 1 7 | jar #efe6cf #2f5d34 #2f5d34 | Nonna Says | Alfredo | pasta sauce | mushroom
salsa jar 9.4 13 9.4 2 7 | jar #9e2a16 #fff #ffcf3f | Tres Patos | Salsa | medium | tomato
pickles jar 9.6 17 9.6 1 8 | jar #5a7a2a #fff #ffe88a | Root Cellar | Dill Pickles | garlic | cucumber
olives jar 7.4 14 7.4 1 8 | jar #6b7a2e #fff #e2c56b | Nonna Says | Green Olives | stuffed | bowl:peas
strawberryjam jar 7.8 11 7.8 2 8 | jar #a4122a #fff #fff | Stone Fence | Strawberry Jam | pure | strawberry
marmalade jar 7.8 11 7.8 2 8 | jar #d9760f #fff #fff | Stone Fence | Marmalade | Seville orange | orange
honey jar 7.8 11 7.8 2 8 | jar #d99a1c #3a2208 #fff | Stone Fence | Honey | pasteurized no. 1 | bee
peanutbutter jar 9.2 14 9.2 1 6 | jar #b9773a #fff #1f7a45 | Split Rail | Peanut Butter | smooth | nuts
maplesyrup slim 7.2 18 7.2 1 8 | jar #6b3214 #fff #d6382a | Stone Fence | Maple Syrup | amber, rich | maple
flour sack 20 32 11 1 1 | plain #fbf8f0 #1f3f7a #c4362b | Water Wheel | All Purpose Flour | 5 kg | wheat
sugar sack 15 24 10 1 1 | plain #f7f7fa #c0243c #1e5fa8 | Snowfence | White Sugar | 2 kg | cubes
cakemix box 13 19 4 1 2 | top #fff #8b1e5a #f2a0bd | Aunt Edna | Vanilla Cake Mix | moist | cakeslice
browniemix box 13 19 4 1 2 | top #4a2414 #fff #e9b872 | Aunt Edna | Brownie Mix | fudgy | brownie
bakingsoda box 7 12 4 2 1 | plain #f08a24 #fff #1e5fa8 | Snowfence | Baking Soda | pure | cubes
chocchips bag 13 18 5 1 5 | window #5a2d16 #fff #e9b872 | Aunt Edna | Chocolate Chips | semi sweet | chips:choc
oil bottle 8.6 27 8.6 1 8 | oil #e8b63a #1f6b36 #fff | Yellow Door | Canola Oil | 1 L | sunflower
oliveoil slim 7.4 27 7.4 1 8 | oil #66752c #fff #e2c56b | Nonna Says | Extra Virgin | olive oil | olive
vinegar jug 13 27 13 1 5 | plain #f2f4f6 #2b4a7a #2b4a7a | Snowfence | White Vinegar | 4 L | none
ketchup squeeze 9.6 21 6.4 1 7 | oval #b8171d #fff #fff | Ladle | Ketchup | tomato | tomato
mustard squeeze 8 18 5.6 1 7 | oval #f3c11b #7a1f1a #7a1f1a | Ladle | Mustard | yellow | none
mayo jar 9.6 15 9.6 1 5 | jar #f4f1e4 #1e4fa3 #ffd23f | Ladle | Mayonnaise | real | egg
bbqsauce slim 7.6 21 7.6 1 7 | jar #3a130c #f7c66b #d6382a | Slow Smoke | Barbecue Sauce | hickory | flame
hotsauce slim 5.2 15 5.2 1 8 | jar #c92a14 #fff #ffd23f | Diablo Lake | Hot Sauce | aged | flame
soysauce slim 6.4 17 6.4 1 8 | jar #2a120b #fff #c4362b | Paper Kite | Soy Sauce | naturally brewed | none
pepperspice jar 4.6 11 4.6 1 7 | spice #2f2f33 #fff #9aa0a6 | Tin Kettle | Black Pepper | ground | none
paprika jar 4.6 11 4.6 1 7 | spice #a8321c #fff #ffd98a | Tin Kettle | Paprika | sweet | none
cinnamon jar 4.6 11 4.6 1 7 | spice #8a5228 #fff #ffe2b0 | Tin Kettle | Cinnamon | ground | none
oregano jar 4.6 11 4.6 1 7 | spice #4e6b34 #fff #dfe9c8 | Tin Kettle | Oregano | leaves | leaf
plainchips bag 26 36 11 1 7 | chips #e6d3a8 #4a2f16 #fff | Lakeshore | Classic | potato chips | chips:potato
ketchupchips bag 26 36 11 1 7 | chips #c4151c #fff #ffd23f | Lakeshore | Ketchup | potato chips | chips:ketchup
bbqchips bag 26 36 11 1 7 | chips #5a1c12 #ffc861 #e8591c | Lakeshore | Smoky BBQ | potato chips | chips:potato
dillchips bag 26 36 11 1 7 | chips #2f8a3c #fff #d9f0a4 | Lakeshore | Dill Pickle | potato chips | chips:potato
nachos bag 25 35 11 1 7 | chips #d9622a #fff #ffe9a0 | Tres Patos | Nacho Cheese | corn tortilla chips | chips:nacho
popcorn bag 22 32 11 1 6 | chips #1d4e9c #fff #ffd84d | Front Row | Butter Popcorn | ready to eat | popcorn
pretzels bag 20 30 9 1 6 | window #20437a #fff #e8c06a | Lakeshore | Pretzels | twists | pretzel
crackers box 20 14 6 2 2 | top #c22026 #fff #f7d774 | Porch Light | Snack Crackers | original | cracker
crispbread box 11 21 7 1 2 | band #2b6e8f #fff #e9c98a | Fjellby | Crispbread | rye | cracker
chocolatecookies bag 20 16 7 2 6 | window #1f4d8f #fff #e9b872 | Aunt Edna | Chocolate Chip | cookies | cookies:chip
sandwichcookies box 22 15 5 2 4 | top #5a2340 #fff #ffe0a8 | Porch Light | Double Deckers | sandwich cookies | cookies:sandwich
maplecookies box 18 12 6 2 4 | top #b5651d #fff #fff3d6 | Porch Light | Maple Creams | sandwich cookies | cookies:maple
granolabars box 15 13 5 2 2 | band #3f8a4a #fff #ffd98a | Oak Lane | Chewy Bars | oats & honey | bar
fruitsnacks box 15 13 6 2 2 | burst #e23c7a #fff #ffe14d | Hopscotch | Fruit Gummies | 10 pouches | gummies
chocbar box 9 3.4 17 4 3 | plain #1f6f78 #fff #e8c35a | Alpenglow | Milk Chocolate | bar | bar
darkchoc box 9 3.4 17 4 3 | plain #1b1b1f #d9b26a #d9b26a | Alpenglow | Dark 70% | bar | bar
candybag bag 16 21 5 1 6 | burst #19a0b8 #fff #ffe14d | Hopscotch | Sour Worms | family size | gummies
gum box 9 6 5 3 3 | plain #1e7fd0 #fff #fff | Snowbank | Peppermint | gum | none
peanuts cyl 10 15 10 1 5 | band #1c3f7c #fff #e9b14c | Split Rail | Salted Peanuts | dry roasted | nuts
mixednuts jar 10 14 10 1 7 | jar #8a5a2c #fff #ffd98a | Split Rail | Mixed Nuts | deluxe | nuts
groundcoffee cyl 13 16 13 1 5 | band #a31621 #fff #f3d9a4 | Tin Kettle | Original Roast | ground coffee | cup
coffeebeans bag 14 26 9 1 4 | craft #2c2320 #f3e3c8 #d9813a | Tin Kettle | Dark Roast | whole bean | beansheap
coffeepods box 19 14 14 1 2 | band #3a5a3c #fff #f3d9a4 | Tin Kettle | House Blend | 30 pods | cup
instantcoffee jar 9 16 9 1 7 | jar #5a3018 #fff #e8c35a | Tin Kettle | Instant | rich | cup
tea box 14 12 7 2 2 | oval #1c6a4a #fff #e2c56b | Birch Hill | Orange Pekoe | 72 tea bags | cup
greentea box 14 9 7 2 2 | oval #dfe8c4 #2f6b36 #2f6b36 | Birch Hill | Green Tea | 20 tea bags | leaf
hotchocolate cyl 11 15 11 1 4 | band #6b3a1c #fff #f2a0bd | Aunt Edna | Hot Chocolate | with marshmallows | cup
cola bottle 11 32 11 1 8 | drink #2a0f0a #fff #b5481a | Fizzwell | Fizzwell Cola | 2 L | bubbles
gingerale bottle 11 32 11 1 8 | drink #b58a2a #fff #ffe9b0 | Birch Hill | Ginger Ale | 2 L | bubbles
orangepop bottle 11 32 11 1 8 | drink #f07818 #fff #fff | Fizzwell | Orange | 2 L | bubbles
lemonlime bottle 11 32 11 1 8 | drink #6cbf3c #fff #ffe14d | Fizzwell | Lemon Lime | 2 L | bubbles
colacase box 41 13 27 5 4 | case #b5481a #fff3dc #fff3dc | Fizzwell | Fizzwell Cola | 12 x 355 mL | cans:cola
gingercase box 41 13 27 5 4 | case #8a6a1c #fff #ffe9b0 | Birch Hill | Ginger Ale | 12 x 355 mL | cans:ginger
sparklingcase box 41 13 27 5 4 | case #e9f4f8 #1a7fa8 #1a7fa8 | Deep Dipper | Sparkling Lime | 12 x 355 mL | lime
watercase crate 40 21 27 4 7 | watercase #8fc4e6 #fff #1460a8 | Deep Dipper | Spring Water | 24 x 500 mL | none
waterbottle bottle 6.6 21 6.6 1 9 | drink #a9d2ec #fff #1460a8 | Deep Dipper | Spring Water | 500 mL | none
sportsdrink bottle 8.4 21 8.4 1 8 | drink #2a7fe0 #fff #ff7a1a | Second Wind | Blue Ice | electrolytes | bolt
energydrink can 5.4 16.6 5.4 1 7 | tall #20242c #ffb62e #ffb62e | Barn Cat | BARN CAT | energy, awake all night | cat
applejuice bottle 11 25 11 1 8 | oil #e0a02c #b3261e #fff | Crooked Orchard | Apple Juice | pure | redapple
cranberry bottle 11 25 11 1 8 | oil #9c1230 #fff #fff | Crooked Orchard | Cranberry | cocktail | gummies
juiceboxes box 15 11 11 2 4 | burst #2fa84f #fff #ffe14d | Hopscotch | Juice Boxes | 8 x 200 mL | orange
soymilk gable 7 24 7 1 4 | carton #2f7f9f #fff #e9d3a0 | Oak Lane | Oat Drink | unsweetened | wheat
milk gable 9.4 24 9.4 1 4 | carton #fff #1c5fb0 #1c5fb0 | Maple Dairy | 2% Milk | partly skimmed | cow
skimmilk gable 9.4 24 9.4 1 4 | carton #fff #5fa8d8 #5fa8d8 | Maple Dairy | Skim Milk | 0% | cow
wholemilk gable 9.4 24 9.4 1 4 | carton #fff #c4262e #c4262e | Maple Dairy | Homo Milk | 3.25% | cow
chocmilk gable 9.4 24 9.4 1 4 | carton #6a3a1e #fff #fff | Maple Dairy | Chocolate Milk | 1% | cow
milkbags sack 25 27 10 1 7 | milkbag #f3f6fa #1c5fb0 #1c5fb0 | Maple Dairy | 2% Milk | 4 L, 3 bags | cow
milkjug jug 15 25 15 1 5 | plain #f7fafc #1c5fb0 #c4262e | Maple Dairy | 2% Milk | 4 L | cow
cream gable 7 19 7 1 4 | carton #fff #7a3fa0 #7a3fa0 | Maple Dairy | 10% Cream | half & half | cup
orangejuice gable 9.4 24 9.4 1 4 | carton #f7941d #fff #1f7a45 | Yellow Door | Orange Juice | no pulp | orange
ojjug jug 14 26 14 1 7 | fill #f6a11e #1f6b36 #fff | Yellow Door | Orange Juice | 2.63 L | orange
yogurt tub 11 11 11 2 4 | tub #fff #c42a5a #f2a0bd | Maple Dairy | Strawberry Yogurt | 650 g | strawberry
plainyogurt tub 11 11 11 2 4 | tub #fff #2a6fb0 #bcd9ef | Maple Dairy | Greek Yogurt | plain | none
smallyogurt tub 6.8 7 6.8 3 4 | tub #fff #7a3fa0 #c8a8e0 | Maple Dairy | Blueberry | 100 g | blueberry
sourcream tub 11 9 11 2 4 | tub #fff #1f7a45 #bfe0c4 | Maple Dairy | Sour Cream | 14% | none
butter box 13 7 7 3 3 | plain #f7e7a6 #1c5fb0 #c4262e | Maple Dairy | Butter | salted 454 g | cow
margarine tub 13 9 13 2 4 | tub #f6d64a #1f6b36 #fff | Yellow Door | Margarine | soft | sunflower
cheddar box 14 7 5 3 5 | cheese #f08c1e #fff #c4262e | Maple Dairy | Marble Cheddar | 400 g | cheese
mozzarella box 14 7 5 3 5 | cheese #f4f0dc #1f7a45 #1f7a45 | Maple Dairy | Mozzarella | 400 g | cheese
shredded bag 16 19 4 1 6 | window #1f5fa8 #fff #f08c1e | Maple Dairy | Tex-Mex | shredded | shred
eggs eggs 30 7 10.5 3 2 | eggs #d9dde0 #c4262e #ffd23f | Long Lane | Large Eggs | 12, grade A | egg
browneggs eggs 30 7 10.5 3 2 | eggs #c9b08a #3b2a1b #4d7a35 | Oak Lane | Free Run Eggs | 12, brown | egg
hummus tub 11 6 11 3 5 | tub #e9d3a0 #7a3218 #7a3218 | Tres Patos | Hummus | classic | none
whitebread bread 30 12 12 1 6 | bread #f4f0e6 #c4262e #ffd23f | Breadbox | White | sliced bread | wheat
wholewheat bread 30 12 12 1 6 | bread #b5803f #fff #6b3f22 | Breadbox | Whole Wheat | sliced bread | wheat
multigrain bread 30 12 12 1 6 | bread #2f6b45 #fff #e9c98a | Breadbox | 12 Grain | sliced bread | wheat
bagels bag 24 14 11 2 6 | window #1f3f7a #fff #e9c98a | Breadbox | Bagels | 6 plain | bagel
hamburgerbuns bag 26 20 9 1 6 | window #c4362b #fff #e9c98a | Breadbox | Hamburger Buns | 8 | buns
tortillas bag 24 25 4 1 5 | window #2f8a4a #fff #f2e3bf | Tres Patos | Tortillas | 10 large | tortilla
groundbeef tray 20 5.5 15 2 7 | meat #b8463c #fff #fff | Lean Ground Beef | 9.47 | kg 11.99 | meat:ground
steak tray 26 4.5 18 2 7 | meat #a3322c #fff #fff | Striploin Steak | 21.40 | kg 37.46 | meat:steak
porkchops tray 24 5 18 2 7 | meat #dba08c #fff #fff | Pork Chops | 8.12 | kg 9.90 | meat:chop
chickenbreast tray 22 5.5 16 2 7 | meat #eec2a6 #fff #fff | Chicken Breast | 13.88 | kg 17.61 | meat:breast
drumsticks tray 24 6 17 2 7 | meat #e2ae8c #fff #fff | Drumsticks | 7.35 | kg 6.59 | meat:drum
bacon box 17 21 2.5 1 7 | meat #c4685a #fff #fff | Bacon | Naturally Smoked | 375 g | meat:bacon
sausages tray 22 5 16 2 7 | meat #b86a56 #fff #fff | Italian Sausage | 9.99 | hot | meat:sausage
fishfillet tray 24 4.5 17 2 7 | meat #f0906a #fff #fff | Atlantic Salmon | 14.26 | kg 28.64 | meat:salmon
frozenpizza box 29 29 3.6 1 3 | pizza #1b3f86 #fff #d5202a | Nonna Says | Pepperoni | thin crust pizza | pizza:pepperoni
veggiepizza box 29 29 3.6 1 3 | pizza #1f6b3a #fff #ffd23f | Nonna Says | Garden Veggie | thin crust pizza | pizza:veggie
frozenpeas bag 20 26 6 1 5 | frozen #1f7a45 #fff #cfe9f7 | Long Lane | Green Peas | frozen 750 g | bowl:peas
frozenmix bag 20 26 6 1 5 | frozen #e8a01c #fff #cfe9f7 | Long Lane | Mixed Vegetables | frozen 750 g | heap:mix
frozenberries bag 20 26 6 1 5 | frozen #7a2c6f #fff #f7d0e2 | Crooked Orchard | Berry Blend | frozen 600 g | heap:berries
fries bag 24 32 7 1 5 | frozen #c4262e #ffd84d #fff | Lakeshore | Crinkle Fries | 1 kg | fries
icecream tub 13 14 13 1 5 | tub #f6dfe6 #a3245a #f2a0bd | Cold Porch | Strawberry | ice cream 1.5 L | cone:pink
vanillaicecream tub 13 14 13 1 5 | tub #fbf3dc #1f3f7a #e9c98a | Cold Porch | Vanilla Bean | ice cream 1.5 L | cone:vanilla
popsicles box 20 14 9 1 3 | burst #28a0dc #fff #ff5fa0 | Snowbank | Ice Pops | 12 | popsicle
frozendinner box 24 17 4 2 3 | top #9c1c2c #fff #ffd98a | Ladle | Roast Beef Dinner | with gravy | dinner
fishsticks box 22 15 5 2 3 | top #1c5fa0 #fff #ffd84d | Tin Boat | Fish Sticks | 30 | fish
waffles box 17 14 9 1 3 | burst #f2c12e #b3261e #fff | Hopscotch | Waffles | 8 | waffle
dishsoap flask 9 23 5.4 1 8 | clean #2f9fe0 #fff #fff | Gleamwell | Dish Soap | cuts grease | bubbles
greensoap flask 9 23 5.4 1 8 | clean #59b83a #fff #fff | Gleamwell | Green Apple | dish soap | bubbles
detergent flask 20 27 11 1 6 | clean #148f86 #fff #ffe14d | Wringer | Fresh Linen | laundry, 64 loads | leaf
bluedetergent flask 20 27 11 1 6 | clean #3a5fb0 #fff #7fd0f7 | Clothesline | Cold Water | laundry, 64 loads | cloud
softener flask 16 26 9 1 6 | clean #b99be0 #fff #fff | Featherbed | Lavender | fabric softener | flower
pods tub 18 17 13 1 5 | clean #148f86 #fff #e8591c | Wringer | Little Loads | 42 | bubbles
bleach jug 14 28 14 1 5 | plain #f4f8fb #1c5fb0 #1c5fb0 | Gleamwell | Bleach | 3.6 L | none
spraycleaner spray 11 28 7 1 7 | clean #2fb8a0 #fff #ffe14d | Gleamwell | All Purpose | cleaner | bubbles
glasscleaner spray 11 28 7 1 8 | clean #58b8f0 #fff #fff | Gleamwell | Glass | streak free | bubbles
sponges bag 16 12 4 2 4 | window #f2c12e #1c5fb0 #1f7a45 | Gleamwell | Sponges | 6 | sponge
garbagebags box 24 12 9 2 2 | plain #1b1b1f #fff #f2c12e | Stout | Garbage Bags | 40 large | bagpic
foil box 31 5.4 5.4 4 3 | plain #c4c9ce #1c3f7c #c4262e | Stout | Aluminum Foil | 30 m | none
toiletpaper rolls 34 23 23 2 5 | paper #dcebf7 #1c5fb0 #7fb8e8 | Snowfence | Bathroom Tissue | 12 = 24 | cloud
toiletpaper2 rolls 34 23 23 2 5 | paper #f3e3ee #8b3f8f #d9a0d0 | Featherbed | Ultra Soft | 12 = 24 | flower
papertowels rolls 32 27 22 1 5 | paper #e7f3e2 #1f7a45 #7cc08a | Snowfence | Paper Towels | 6 | leaf
tissues box 23 9 12 3 2 | floral #cfe6ee #2b6e8f #f2a0bd | Featherbed | Facial Tissue | 3 ply | flower
diapers bag 32 30 18 2 5 | paper #9fd8d2 #1c5f6a #ffe14d | Tiny Mittens | Diapers | size 4, 60 | baby
wipes box 21 10 11 3 4 | paper #eaf6f4 #1c8f8a #9fd8d2 | Tiny Mittens | Baby Wipes | 80 | baby
formula cyl 13 17 13 1 5 | band #f3c14c #3b2a6b #fff | Tiny Mittens | Infant Formula | stage 1 | baby
babyfood jar 5.8 7.4 5.8 2 7 | jar #f0a24c #fff #fff | Tiny Mittens | Sweet Potato | stage 2 | sweetpotato
dogfood sack 40 62 15 1 2 | pet #8c1f2b #fff #ffd98a | Porch Dog | Adult Dog | chicken & rice 16 kg | dog
catfood sack 26 38 11 1 2 | pet #3a5f9c #fff #ffd98a | Windowsill | Indoor Cat | salmon 4 kg | cat
dogcans can 8.4 11 8.4 2 6 | pet #2f6b45 #fff #ffd98a | Porch Dog | Beef Stew | for dogs | dog
catlitter jug 22 30 19 1 3 | pet #28a0b8 #fff #ffe14d | Windowsill | Clumping Litter | 7 kg | cat
treats bag 16 22 6 1 5 | pet #e8841c #fff #7a2c12 | Porch Dog | Biscuits | small breed | bone
shampoo flask 7.4 21 4.8 1 8 | beauty #1c6f8f #fff #d9f0f7 | Quiet Cove | Shampoo | moisture | drop
conditioner flask 7.4 21 4.8 1 8 | beauty #f0ead8 #8f5a1c #d9b26a | Quiet Cove | Conditioner | repair | drop
bodywash flask 8.4 23 5.4 1 8 | beauty #8f3f7f #fff #f7c8e4 | Quiet Cove | Body Wash | berry | flower
mensbody flask 8.4 23 5.4 1 8 | beauty #20242a #fff #e8591c | Fieldstone | Body Wash | cedar | leaf
lotion flask 8 22 5 1 6 | beauty #fbfbf7 #1c5fb0 #7fb8e8 | Quiet Cove | Lotion | unscented | drop
toothpaste box 19 4.4 4 4 3 | plain #2f9f8a #fff #1c5f6a | Snowbank | Whitening | toothpaste | none
mouthwash bottle 9 22 9 1 9 | drink #1fa88f #fff #fff | Snowbank | Cool Mint | 1 L | none
soapbars box 16 7 6 3 2 | plain #f7f2ea #2f7f6f #2f7f6f | Quiet Cove | Soap | 4 bars | leaf
deodorant flask 6 14 3.4 1 6 | beauty #1c3f7c #fff #7fd0f7 | Fieldstone | Fresh | 24 h | none
painrelief box 7 11 4.4 2 2 | med #c4161c #fff #fff | Feelwell | Extra Strength | 100 caplets | pill
coldflu box 12 9 4 3 2 | med #1c4fa3 #fff #f28c28 | Feelwell | Cold & Flu | day / night | pill
vitamins jar 6.6 12 6.6 1 5 | med #f2a01c #fff #1f7a45 | Feelwell | Vitamin D | 1000 IU | sunpic
bandages box 9 9 4 3 2 | med #fff #c4161c #e9b98a | Feelwell | Bandages | 60 | plaster
allergy box 9 9 3 3 2 | med #4fb0a0 #fff #fff | Feelwell | Allergy | 30 tablets | flower
brickset box 38 28 6 1 3 | toy #f2c12e #d5202a #1c5fb0 | Stackem | Barn Builder | 428 pieces, 6+ | bricks
spaceset box 38 28 6 1 3 | toy #101c3f #7fd0f7 #e8591c | Stackem | Star Base | 612 pieces, 8+ | rocket
doll box 16 32 6 1 4 | toy #f25fa8 #fff #ffe14d | Rag & Button | Skater Sue | 3+ | doll
racecar box 30 14 12 2 3 | toy #d5202a #fff #ffe14d | Crankcase | Street Racer | radio control | car
truckset box 34 20 14 1 3 | toy #f28c28 #1b1b1f #fff | Crankcase | Dump Truck | 3+ | truck
boardgame box 27 27 5 3 3 | toy #5a2c86 #fff #ffd23f | Rainy Day | Moat | 2-6 players | castle
puzzle box 30 23 5 3 3 | toy #2f8f6f #fff #fff | Rainy Day | 1000 Piece Puzzle | autumn lake | lake
dinosaur box 26 20 11 1 3 | toy #4f8f2c #fff #ffd23f | Rag & Button | Lawnosaurus | roars | dino
paint can 17 19 17 2 6 | hardware #f7f7f4 #1c3f7c #c4262e | Workbench | Interior Paint | eggshell, 3.7 L | brush
motoroil flask 13 26 8 1 5 | hardware #24507a #fff #f28c28 | Crankcase | 5W-30 | synthetic, 4.7 L | drop
washerfluid jug 15 30 15 1 8 | fill #2f8fe8 #fff #fff | Crankcase | Washer Fluid | -40 | snow
battery box 24 19 17 1 3 | hardware #1b1b1f #fff #f28c28 | Crankcase | Car Battery | 650 CCA | bolt
cooler box 44 34 30 1 3 | hardware #c4262e #fff #fff | Workbench | Cooler | 45 L | snow
lightbulbs box 12 11 6 3 2 | hardware #f7f7f4 #1f7a45 #f2c12e | Pixelpond | LED Bulb | 60 W, soft white | bulb
batteriesaa box 9 12 2 1 3 | hardware #2f6b45 #fff #ffe14d | Yard Light | AA | 16 pack | bolt
toolset box 34 24 8 1 3 | hardware #1c3f7c #fff #f28c28 | Workbench | Tool Set | 94 pieces | wrench
soilbag sack 42 60 15 1 2 | garden #2f5a2c #fff #f2c12e | Muddy Boots | Potting Soil | 25 L | plantpic
fertilizer sack 34 46 11 1 2 | garden #1f7a45 #ffe14d #fff | Muddy Boots | Lawn Food | 30-0-3 | grass
seeds box 9 13 1 1 2 | garden #f4ead2 #2f6b36 #d5202a | Muddy Boots | Tomato Seeds | heirloom | tomato
headphones box 19 23 9 1 3 | tech #f4f5f7 #1b1b1f #1c8fe0 | Pixelpond | Wireless | noise cancelling | phones
speaker box 18 13 12 2 3 | tech #1b1b1f #fff #28c0a0 | Pixelpond | Thump | wireless speaker | speaker
tablet box 19 26 4 1 3 | tech #fff #1b1b1f #6a4fe0 | Pixelpond | Slate 10 | 64 GB | tabletpic
game box 13 17 1.4 1 5 | tech #1c5fd8 #fff #ffe14d | Basement | Gravel Rally | 1-4 players | car
gameblue box 13 17 1.4 1 5 | tech #2b1b4f #fff #ff5fa0 | Basement | Castle Lamp | adventure | castle
tvbox box 124 76 14 1 3 | tech #1b2a4a #fff #28c0f0 | Pixelpond | 55" 4K | smart TV | tvpic
toaster box 31 22 20 1 3 | home #f4f5f7 #1b1b1f #c4262e | Tin Kettle | 4 Slice Toaster | steel | toasterpic
kettle box 21 25 20 1 3 | home #e9edf0 #1c5f7a #1c5f7a | Tin Kettle | Kettle | 1.7 L | kettlepic
pans box 32 32 12 1 3 | home #22262c #fff #e8591c | Breadbox | Pan Set | non stick | pan
candle jar 8.6 10 8.6 2 8 | jar #7a2c4f #fff #f7c8e4 | Birch Hill | Mulberry | candle | flame
bin crate 42 30 34 3 6 | bin #a9c4d8 #fff #2f6fa8 | Stout | 52 L | storage bin | none
greybin crate 42 30 34 3 6 | bin #55606b #fff #1b1b1f | Stout | 52 L | storage bin | none
towelblue fold 32 6 24 5 0 | cloth #3f6f9c #35608a #fff | | | | terry
towelwhite fold 32 6 24 5 0 | cloth #e9e6df #d9d6cf #fff | | | | terry
towelsage fold 32 6 24 5 0 | cloth #8fa88a #829a7e #fff | | | | terry
jeans fold 30 5 26 6 0 | cloth #2c4668 #22385a #c9964a | | | | denim
tshirts fold 28 3.6 26 7 0 | cloth #b8323a #a82c34 #fff | | | | knit
sweater fold 32 6 28 4 0 | cloth #d9c9a8 #c9b896 #fff | | | | knit
shirtnavy shirt 46 66 20 1 0 | cloth #25365a #1c2a48 #fff | | | | stripe
shirtplaid shirt 46 66 20 1 0 | cloth #a8322c #1f3f2f #f0e0c0 | | | | plaid
shirtgreen shirt 46 66 20 1 0 | cloth #4f6f4a #45633f #fff | | | | knit
shirtfloral shirt 44 66 20 1 0 | cloth #f3ece4 #c4506a #4f8f5a | | | | floral
shirtgrey shirt 46 66 20 1 0 | cloth #8d9299 #7f848b #fff | | | | knit
shirtyellow shirt 44 64 20 1 0 | cloth #e8b23a #dba42c #fff | | | | knit
shoebox box 33 12 20 5 2 | plain #d9772c #fff #1b1b1f | Fieldstone | Trail Runner | size 10 | none
sneakers box 33 12 20 5 2 | plain #2c3f5f #fff #7fd0f7 | Fieldstone | Court | size 8 | none
magazine box 21 27 1 1 5 | mag #d5202a #fff #ffe14d | DOCK & CANOE | Summer Issue | 101 ideas | lake
magazine2 box 21 27 1 1 5 | mag #f4f0e6 #1b1b1f #c4506a | Potluck | Harvest Dinners | easy | dinner
paperback box 11 18 2.6 1 3 | mag #1c2f4f #e8c35a #fff | N. O. Body | THE LONG LAKE | a novel | lake
chips6 box 34 26 24 2 1 | kraft #c69c6d #6b4a2c #6b4a2c | Lakeshore | Lakeshore Chips | 24 x 66 g | none
carton box 40 30 30 3 1 | kraft #c49a6a #6b4a2c #6b4a2c | | THIS SIDE UP | | arrows
kraftcrate crate 40 18 30 1 1 | kraft #b98d5e #2f6b36 #2f6b36 | Long Lane | FRESH PRODUCE | | none
potatobag bag 28 38 16 1 3 | netbag #e8dcc0 #1f6b36 #c4262e | Long Lane | Russet Potatoes | 10 lb | heap:potato
onionbag bag 22 30 13 1 3 | netbag #d9862c #fff #7a2c12 | Long Lane | Yellow Onions | 3 lb | heap:onion
applebag bag 24 28 13 1 6 | netbag #d8e8d0 #c4262e #1f6b36 | Crooked Orchard | McIntosh | 3 lb | heap:redapple
orangebag bag 24 28 13 1 4 | netbag #f3901d #fff #1f6b36 | Yellow Door | Navel Oranges | 3 lb | heap:orange
carrotbag bag 18 30 8 1 6 | netbag #f28c28 #fff #1f6b36 | Long Lane | Carrots | 2 lb | heap:carrots
saladbox box 24 11 17 2 8 | salad #4f8f3a #fff #1f5a2c | Oak Lane | Spring Mix | organic | salad
spinachbox box 24 11 17 2 8 | salad #2f6b2c #fff #1f5a2c | Oak Lane | Baby Spinach | organic | salad
strawberrybox box 19 9 12 2 7 | clam #c4161c #fff #1f6b36 | Stone Fence | Strawberries | 454 g | heap:strawberry
blueberrybox box 11 6 11 3 7 | clam #2f3f7a #fff #1f6b36 | Stone Fence | Blueberries | 170 g | heap:blueberry
raspberrybox box 11 5 11 3 7 | clam #c42a4a #fff #1f6b36 | Stone Fence | Raspberries | 170 g | heap:raspberry
cherrytomato box 14 8 11 3 7 | clam #d5281c #fff #1f6b36 | Long Lane | Grape Tomatoes | 1 pint | heap:roma
sandwich box 17 10 9 2 7 | clam #d9b27a #fff #c4262e | Deli | Turkey & Swiss | fresh today | sandwich
tomatocan can 15 18 15 1 6 | band #b8241f #fff #f1e0b8 | Nonna Says | Crushed Tomatoes | 2.84 L | heap:tomato
sunscreen flask 7 18 4.4 1 7 | beauty #f7a823 #fff #fff | Shady Side | Sunscreen | SPF 50 | sunpic
bugspray can 5.6 17 5.6 1 6 | tall #2f6b2c #fff #ffe14d | No Thanks | NO THANKS | mosquito spray | leaf
charcoal sack 32 48 13 1 1 | plain #26282c #fff #d5502a | Slow Smoke | Charcoal | 8 kg | flame
magazine3 box 21 27 1 1 5 | mag #2f6b45 #fff #ffe14d | TRACTOR & I | We Grew Apart | bale by bale | grass
magazine4 box 21 27 1 1 5 | mag #f2c12e #7a1430 #fff | OVER THE FENCE | Neighbours Tell All | 14 pages of hedges | flower
giftcard box 9 13 .6 1 6 | burst #2fa0a8 #fff #ffe14d | For You | Gift Card | say it with plastic | flower
tote tote 36 34 20 1 1 | tote #1f58b0 #fff #ffc220 | | | | leaf
totered tote 36 34 20 1 1 | tote #a8222a #fff #ffe8c0 | | | | leaf
totegreen tote 36 34 20 1 1 | tote #e8b21c #1f6b36 #1f6b36 | | | | leaf
paperbag tote 30 38 18 1 0 | tote #c49a6a #6b4a2c #6b4a2c | | | | leaf
jeanshang pants 40 98 9 1 0 | cloth #34506f #22385a #c9964a | | | | denim
khakihang pants 40 98 9 1 0 | cloth #b59a6c #a88c5e #fff | | | | knit
dress dress 46 100 16 1 0 | cloth #2f5f7a #f7d9a0 #e88a6a | | | | floral
hoodie shirt 50 68 22 1 0 | cloth #3f7f7a #37716c #fff | | | | knit`.trim().split('\n').map(l => { const p = l.split('|').map(s => s.trim()), [k, g, w, h, d, n, s] = p[0].split(/\s+/), [st, bg, fg, ac] = p[1].split(/\s+/); return { k, g, w: w / 100, h: h / 100, d: d / 100, n: +n, s: +s / 9, st, bg, fg, ac, brand: p[2], title: p[3], sub: p[4], pic: p[5] }; });
