/*
 * Seven Kingdoms: Ancient Adversaries - 7k-moderno
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 */


//Filename    : OENCYTXT.cpp
//Description : Texts of the encyclopedia, as messages instead of painted pictures

#include <locale.h>
#include <string.h>

#include <OENCYTXT.h>
#include <OGAMESET.h>
#include <OSYS.h>
#include <OUNITRES.h>
#include "gettext.h"

//--------- Define constant ---------//

enum { POWER_PER_DAY=5 };			// what Unit::next_day() adds to cur_power

//---------- Define struct EncyAttack -----------//

// An attack of the combat sheet. The numbers are not here: they come from the
// record attack_id of that unit in UNITATTK (UnitInfo::first_attack+attack_id-1).

struct EncyAttack
{
	char			unit_id;
	char			attack_id;				// ATTK_ID in UNITATTK
	const char* heading;					// with a %s for the weapon
	const char* weapon;
	const char* note;						// NULL if none
	const char* delay;					// with a %d for the delay
};

//---------- Define struct EncyDefense -----------//

// The shield. The combat level comes from UnitInfo::guard_combat_level.

struct EncyDefense
{
	char			unit_id;
	const char* heading;
	const char* note;						// NULL if none
};

//-------- Define the texts of the plates ---------//
//
// In each class, the order is the one of the buttons. The text was read twice
// from the pictures; the spelling mistakes of the pictures are corrected here.
//
// A title without N_() is a word that English uses both for one and for many:
// see plural_name().

static const EncyText ency_text_array[] =
{
	//--------- peoples, in UNIT ---------//

	{ ENCY_PEOPLES, "CHINESE", "Chinese",
		{ N_("Long known for their skills in the martial arts, your Chinese Warriors will "
			"give you a well balanced and devastating attack. Striking like serpents with "
			"their long axes, they are also easily trained archers who will kill from afar.") },
		UNIT_CHINESE },
	{ ENCY_PEOPLES, "EGYPTIAN", N_("Egyptians"),
		{ N_("With his fighting traditions dating back over 3,000 years, your Egyptian "
			"warrior is a master of many skills.") },
		UNIT_EGYPTIAN },
	{ ENCY_PEOPLES, "GREEK", N_("Greeks"),
		{ N_("The Greek Warrior excels in quick, sharp sword thrusts from behind the safety "
			"of his shield. From childhood he is well schooled in the art of war. Training "
			"will introduce no new skills, but will greatly reinforce old ones.") },
		UNIT_GREEK },
	{ ENCY_PEOPLES, "JAPANESE", "Japanese",
		{ N_("The Japanese Warrior is a fast attacking and skilled swordsman. When the blood "
			"lust is upon him, a well trained warrior may dispatch an enemy with a single "
			"stroke.") },
		UNIT_JAPANESE },
	{ ENCY_PEOPLES, "MAYA", "Maya",
		{ N_("Wielding his Jaguar Fang club with incredible skill and power, the Maya "
			"Warrior is devastating in close combat.") },
		UNIT_MAYA },
	{ ENCY_PEOPLES, "INDIAN", N_("Mughuls"),
		{ N_("With their scimitars flashing in the blazing sun, your Mughul warriors will "
			"cleave through enemy ranks like a desert wind.") },
		UNIT_INDIAN },
	{ ENCY_PEOPLES, "NORMAN", N_("Normans"),
		{ N_("The Norman Warrior's value is in his versatility. Apart from his trusty "
			"Broadsword, a well trained Norman will protect himself with his shield and "
			"rain devastation from a distance with bolts from his crossbow.") },
		UNIT_NORMAN },
	{ ENCY_PEOPLES, "PERSIAN", N_("Persians"),
		{ N_("Persians are born archers. Unlike the soldiers of other nations who must be "
			"trained in the use of the bow, your Persian Warriors will enter your service "
			"already skilled in this weapon."),
		  N_("For close-in work, they will fight with their spears, although not with great "
			"skill.") },
		UNIT_PERSIAN },
	{ ENCY_PEOPLES, "VIKING", N_("Vikings"),
		{ N_("Your Vikings are hard swinging, hard fighting soldiers, ideal for close-in and "
			"dirty butchery."),
		  N_("When well trained they will occasionally go berserk and wreak havoc in enemy "
			"ranks.") },
		UNIT_VIKING },
	{ ENCY_PEOPLES, "ZULU", N_("Zulus"),
		{ N_("Rising up from the tall grasses, your Zulu warriors will rain down a "
			"devastating shower of spears upon any who dare to invade their lands.") },
		UNIT_ZULU },

	//--------- weapons, in UNIT ---------//

	{ ENCY_WEAPONS, "CATAPULT", N_("Catapults"),
		{ N_("Catapults are your most basic weapon of defense."),
		  N_("They may be researched from the levels of Mark I to Mark III. Higher Marks "
			"will be the more powerful."),
		  N_("Marks II and III will fire flaming naphtha projectiles instead of stones.") },
		0 },
	{ ENCY_WEAPONS, "BALLISTA", N_("Ballistae"),
		{ N_("Your Ballistae may fire at targets on the land, on the sea and in the air."),
		  N_("Ballistae may be researched from the levels of Mark I up to Mark III, with the "
			"Mark III being the most powerful.") },
		0 },
	{ ENCY_WEAPONS, "CANNON", "Cannon",
		{ N_("Your Cannon may fire at targets on the land, on the sea and in the air."),
		  N_("Cannon may be researched from the levels of Mark I up to Mark III, with the "
			"Mark III being the most powerful."),
		  N_("Cannon may not be researched until you have finished your research on the "
			"Ballista Mark II.") },
		0 },
	{ ENCY_WEAPONS, "EXPCART", N_("Porcupines"),
		{ N_("Porcupines are strange and frightening weapons - actually mobile carts full of "
			"explosives. To trigger the explosive you must target it with an explosive "
			"missile of your own, from either a Catapult, Cannon or Spitfire."),
		  N_("When one Porcupine explodes next to another it will set off a chain reaction "
			"of explosions."),
		  N_("Porcupines may not be researched until you have finished your research on the "
			"Spitfire Mark II.") },
		0 },
	{ ENCY_WEAPONS, "FLAMETHR", N_("Spitfires"),
		{ N_("Spitfires are well served by their name. Long tongues of flame reach out from "
			"these mobile furnaces to destroy all but the most hardy enemy soldiers."),
		  N_("Spitfires may be researched from Mark I to Mark III versions, though research "
			"may not begin until you have already researched the Mark II Catapult.") },
		0 },
	{ ENCY_WEAPONS, "F_BALLIS", N_("Unicorns"),
		{ N_("Aptly named for their single protruding \"horn\", these Unicorns can be tamed by "
			"no one, not even the purest of maidens. For rapid-fire destruction, Unicorns "
			"cannot be equaled."),
		  N_("Unicorns may be researched from the levels of Mark I up to Mark III, with the "
			"Mark III being the most powerful."),
		  N_("Unicorns may not be researched until you have finished your research on the "
			"Porcupine.") },
		0 },

	//--------- ships, in UNIT ---------//

	{ ENCY_SHIPS, "VESSEL", N_("Traders"),
		{ N_("Traders are your most primitive vessels of trade. As all nations begin with "
			"the knowledge of their construction, there will be no need to research them."),
		  N_("A Trader may carry up to 250 units of raw materials or finished goods. It may "
			"not carry soldiers, workers or peasants.") },
		0 },
	{ ENCY_SHIPS, "TRANSPOR", N_("Transports"),
		{ N_("Transports are your most basic ship used for the movement of workers, soldiers "
			"and peasants across the seas."),
		  N_("As all nations begin with the knowledge of their construction, there will be "
			"no need to research them."),
		  N_("Although a Transport may carry up to nine people or weapons or a combination "
			"of the two, it will remain totally defenseless."),
		  N_("Transports may not carry either raw materials or finished goods.") },
		0 },
	{ ENCY_SHIPS, "CARAVEL", N_("Caravels"),
		{ N_("Caravels, like the Traders, have a goods-carrying capacity of 250 units. They "
			"are more advanced in that they have the protection of a Cannon built in. They "
			"may also carry up to nine people or nine weapons or a combination thereof."),
		  N_("You may not conduct research on Caravels until you have completed your "
			"research on the Cannon Mark I.") },
		0 },
	{ ENCY_SHIPS, "GALLEON", N_("Galleons"),
		{ N_("Galleons are truly the rulers of the seas. They may carry up to nine people or "
			"weapons as well as a cargo of 500 units of finished or unfinished goods. Every "
			"Galleon will be built with a Cannon for protection."),
		  N_("Galleons may not be researched until you have completed your research on the "
			"Caravel.") },
		0 },

	//--------- structures, in FIRM ---------//

	{ ENCY_STRUCTURES, "FORT", N_("Fort"),
		{ N_("Forts are the focus of your Empire's power. It is from here that you issue "
			"commands to your villages and it is here that you train your troops.") },
		0 },
	{ ENCY_STRUCTURES, "FACTORY", N_("Factory"),
		{ N_("Your Factory is where you convert your raw materials into finished goods. With "
			"a full complement of well-trained Factory workers, you will churn out a "
			"never-ending supply of goods and will dominate the markets of your world.") },
		0 },
	{ ENCY_STRUCTURES, "WARFACT", N_("War Factory"),
		{ N_("It is in these War Factories that you produce those weapons that are so "
			"necessary to the preservation of world peace - or at least that piece of the "
			"world that you have chosen to rule as your own.") },
		0 },
	{ ENCY_STRUCTURES, "MARKET", N_("Market"),
		{ N_("The Market is the focal point of your Empire's economy. It is here that you "
			"buy and sell goods and thus generate the monies needed to fund the "
			"construction of a great Empire.") },
		0 },
	{ ENCY_STRUCTURES, "MINE", N_("Mine"),
		{ N_("It is from these Mines that your trained miners extract the raw material to be "
			"used by your Factories. As valuable raw materials are not overly abundant, you "
			"must be prepared to protect them once they are acquired.") },
		0 },
	{ ENCY_STRUCTURES, "INN", N_("Inn"),
		{ N_("Inns are gathering places used by travelers from around the region. Perhaps "
			"exiled from their homelands, perhaps in search of adventure or of gold, these "
			"travelers are a mixed bag of skilled mercenaries, accomplished artisans and "
			"spies.") },
		0 },
	{ ENCY_STRUCTURES, "SCIENCE", N_("Tower of Science"),
		{ N_("It is in your Towers of Science that you do the research in ship and weapons "
			"design that will keep your Empire ahead in the inevitable arms race.") },
		0 },
	{ ENCY_STRUCTURES, "HARBOR", N_("Harbor"),
		{ N_("This busy Harbor is your link to faraway Kingdoms and to your overseas "
			"possessions. It is from here that you launch your fully justified preemptive "
			"strikes against your foes and it is from here that you send out ships to "
			"defend your shores from unprovoked enemy attacks.") },
		0 },

	//--------- seats of power, in SEAT ---------//

	{ ENCY_SEATS, "CHINESE", "Chinese",
		{ N_("When you have acquired the Chinese Scroll of Power you will be able to "
			"construct this Seat of Power. With it you will have the power to summon the "
			"Jing Nung.") },
		0 },
	{ ENCY_SEATS, "EGYPTIAN", N_("Egyptians"),
		{ N_("When you have acquired the Egyptian Scroll of Power you will be able to "
			"construct this Seat of Power. It is here that you can summon Isis, the "
			"Fertility Goddess.") },
		0 },
	{ ENCY_SEATS, "GREEK", N_("Greeks"),
		{ N_("When you have acquired the Greek Scroll of Power you will be able to construct "
			"this Seat of Power. With it you will have the power to summon the Phoenix.") },
		0 },
	{ ENCY_SEATS, "JAPANESE", "Japanese",
		{ N_("When you have acquired the Japanese Scroll of Power you will be able to "
			"construct this Seat of Power. With it you will have the power to summon the "
			"Mind Turner.") },
		0 },
	{ ENCY_SEATS, "MAYA", "Maya",
		{ N_("When you have acquired the Mayan Scroll of Power you will be able to construct "
			"this Seat of Power. With it you will have the power to summon Kukulcan.") },
		0 },
	{ ENCY_SEATS, "INDIAN", N_("Mughuls"),
		{ N_("When you have acquired the Mughul Scroll of Power you will be able to "
			"construct this Seat of Power. It is here that you can summon a Djinni.") },
		0 },
	{ ENCY_SEATS, "NORMAN", N_("Normans"),
		{ N_("When you have acquired the Norman Scroll of Power you will be able to "
			"construct this Seat of Power. With it you will have the power to summon a "
			"Dragon.") },
		0 },
	{ ENCY_SEATS, "PERSIAN", N_("Persians"),
		{ N_("When you have acquired the Persian Scroll of Power you will be able to "
			"construct this Seat of Power. With it you will have the power to summon the "
			"Lord of Healing.") },
		0 },
	{ ENCY_SEATS, "VIKING", N_("Vikings"),
		{ N_("When you have acquired the Viking Scroll of Power you will be able to "
			"construct this Seat of Power. With it you will have the power to summon Thor.") },
		0 },
	{ ENCY_SEATS, "ZULU", N_("Zulus"),
		{ N_("When you have acquired the Zulu Scroll of Power you will be able to construct "
			"this Seat of Power. It is here that you can summon uNkulunkulu.") },
		0 },

	//--------- greater beings, in GOD ---------//

	{ ENCY_GODS, "CHINESE", N_("Jing Nung"),
		{ N_("On your Invocation, the Great Jing Nung will appear in the skies over your "
			"Seat of Power."),
		  N_("When ordered to attack, the Jing Nung's fire balls will spread flaming death "
			"into the ranks of your foes.") },
		0 },
	{ ENCY_GODS, "GREEK", N_("Phoenix"),
		{ N_("When Invoked, the Phoenix will rise from its ashes and appear in the skies "
			"over your Greek Seat of Power."),
		  N_("The Phoenix will enable you to see twice as far as other units and not only "
			"see surface images, but see into the minds of all people, revealing their true "
			"identities. You will also be able to see into all structures and to divine the "
			"activities taking place there.") },
		0 },
	{ ENCY_GODS, "PERSIAN", N_("Lord of Healing"),
		{ N_("Upon your request, the Lord of Healing will fly over any area of the world and "
			"restore the strength of your people and weapons in that area.") },
		0 },
	{ ENCY_GODS, "NORMAN", N_("Dragon"),
		{ N_("When Invoked, a great Dragon will materialize in the skies over your Norman "
			"Seat of Power. Following your commands, it will fly to the skies over the "
			"cities of your foes and strike down with balls of fire. Fear and famine may "
			"follow.") },
		0 },
	{ ENCY_GODS, "JAPANESE", N_("Mind Turner"),
		{ N_("The Mind Turner will fly over the territory of your foes and work his magic on "
			"their feeble minds. Enemy soldiers, workers and peasants will find themselves "
			"less inclined to support their King, sometimes to the point of open revolt.") },
		0 },
	{ ENCY_GODS, "MAYA", N_("Kukulcan"),
		{ N_("The Invoking of the mysterious Kukulcan will give you the magic to increase "
			"the fighting skill of your Mayan soldiers to devastating levels.") },
		0 },
	{ ENCY_GODS, "VIKING", N_("Thor"),
		{ N_("With Thor in the skies your Kingdom will have the power to bring down "
			"devastating Thunderstorms or Tornadoes onto the heads of your foes.") },
		0 },
	{ ENCY_GODS, "EGYPTIAN", N_("Isis"),
		{ N_("The invocation of the Egyptian fertility Goddess Isis will enable you to "
			"increase the population in selected villages.") },
		0 },
	{ ENCY_GODS, "ZULU", N_("uNkulunkulu"),
		{ N_("uNkulunkulu, the \"Old, Old One,\" of the Zulus can be called upon to greatly "
			"increase the leadership skills of Zulu Generals.") },
		0 },
	{ ENCY_GODS, "INDIAN", N_("Djinni"),
		{ N_("The Mughul's Djinni is the spirit of the desert winds who strikes fear into "
			"the hearts of those who would dare to oppose you. This fear will cause enemy "
			"people to harbor resentment against their King, even to the point of betrayal.") },
		0 },

	//--------- Fryhtans, in MONSTER ---------//

	{ ENCY_FRYHTANS, "HOBGLOB", N_("Broosken"),
		{ N_("The spiny growths on their body are as dangerous as any weapon. When slain, "
			"their pelts make superb welcome mats and chastity belts.") },
		0 },
	{ ENCY_FRYHTANS, "SKELETON", N_("Deezboanz"),
		{ N_("Rising again and again from the graves of fallen warriors, Deezboanz retain "
			"none of the flesh or feelings of their former selves. They have, however, kept "
			"and sometimes improved upon their former fighting skills.") },
		0 },
	{ ENCY_FRYHTANS, "GREMJERM", N_("Doink"),
		{ N_("Named after the sound made when they are struck on the head, Doinks are most "
			"easily dispatched by a sword thrust into their squishy midsections.") },
		0 },
	{ ENCY_FRYHTANS, "GNOLL", N_("Droog"),
		{ N_("When these giant dog-faced terrors grind your bones it is not to make bread. "
			"It is because they so thoroughly enjoy it.") },
		0 },
	{ ENCY_FRYHTANS, "GIANTET", N_("Haubudam"),
		{ N_("Two clubs, two heads and two breaths that could stun an ox, the Haubudam are "
			"best struck about the body because if you cut off one head, they will still "
			"have half a mind to thrash you.") },
		0 },
	{ ENCY_FRYHTANS, "HEADLESS", N_("Holgh"),
		{ N_("Heartless, headless and hollow, the Holgh are constantly on the lookout for "
			"fresh meat with which they can temporarily fill their emptiness.") },
		0 },
	{ ENCY_FRYHTANS, "GOBLIN", N_("Ick"),
		{ N_("Sometimes known as the Yuck, the Ick's small size gives them easy access to "
			"your below-the-belt regions, at which they will expertly hack with their rusty "
			"swords.") },
		0 },
	{ ENCY_FRYHTANS, "MAN", N_("Karrotten"),
		{ N_("A wizard's experiment gone awry. Was the quest for larger carrots really worth "
			"the result? When sliced and diced, Karrotten do make a fine addition to Pfith "
			"stew.") },
		0 },
	{ ENCY_FRYHTANS, "GITH", N_("Pfith"),
		{ N_("Being half tortoise, half lizard and half locust makes the Pfith long-lived, "
			"merciless and innumerable. When lightly killed and properly prepared, however, "
			"the Pfith do make a tasty stew.") },
		0 },
	{ ENCY_FRYHTANS, "LYW", N_("Rattus"),
		{ N_("Thousands of years and thousands of tons of rat poison have bred this "
			"creature, resistant to everything but a severed head.") },
		0 },
	{ ENCY_FRYHTANS, "ROCKMAN", N_("Rokken"),
		{ N_("Born of earthquakes, avalanches and mud slides, these horrors are best not "
			"taken on unless your forces are well trained and numerous. Although as dumb as "
			"dirt, a blow from one of their rocky fists will be enough to cripple even a "
			"seasoned warrior.") },
		0 },
	{ ENCY_FRYHTANS, "LIZARD", N_("Sauroid"),
		{ N_("Living fossils who have walked this world for untold ages, the Sauroid still "
			"look upon humans as they looked upon our ancestors - as furry little beings "
			"that make a light, tasty snack.") },
		0 },
	{ ENCY_FRYHTANS, "FIREKIN", N_("Wyrm"),
		{ N_("Although the preferred food of the Wyrm is mud, slime and sewage, they will "
			"gladly feast on the innards of soldiers foolish enough to disturb them.") },
		0 },

	//--------- lairs, in MONSTER ---------//

	{ ENCY_LAIRS, "STRUCT_1", N_("Lairs I"),
		{ N_("Doink"), N_("Wyrm"), N_("Rattus"), N_("Sauroid") },
		0 },
	{ ENCY_LAIRS, "STRUCT_2", N_("Lairs II"),
		{ N_("Deezboanz"), N_("Pfith"), N_("Haubudam") },
		0 },
	{ ENCY_LAIRS, "STRUCT_3", N_("Lairs III"),
		{ N_("Broosken"), N_("Rokken"), N_("Karrotten") },
		0 },
	{ ENCY_LAIRS, "STRUCT_4", N_("Lairs IV"),
		{ N_("Holgh"), N_("Ick"), N_("Droog") },
		0 },
};

static const int ency_text_array_size = sizeof(ency_text_array) / sizeof(ency_text_array[0]);

//-------- Define the texts of the frame ---------//

static const char* class_title_array[ENCY_CLASS_COUNT] =
{
	N_("Peoples"),
	N_("Weapons"),
	N_("Ships"),
	N_("Structures"),
	N_("Seats of Power"),
	N_("Greater Beings"),
	N_("Fryhtans"),
	N_("Lairs"),
};

static const char* label_array[ENCY_LABEL_COUNT] =
{
	N_("Return"),
	N_("Fryhtans I"),
	N_("Fryhtans II"),
	N_("Lairs"),
};

//-------- Define the combat sheets ---------//
//
// Not on the plates, and so not here: the attacks 2 and 3 of the Greeks and the
// attack 2 of the Mughuls, which are variations of the basic one, and the shield
// that the Mughuls carry from combat level 40.
//
// All the numbers of the plates are those of the tables, except the damage of
// the berserker attack of the Vikings: 35 on the plate, 40 in the game.

static const EncyAttack ency_attack_array[] =
{
	{ UNIT_CHINESE,  1, N_("Basic Weapon: %s"),			N_("Chinese Long Axe"),	NULL, N_("Delay between strokes: %d") },
	{ UNIT_CHINESE,  2, N_("Range Weapon: %s"),			N_("Bow and Arrow"),		NULL, N_("Shot Delay: %d") },
	{ UNIT_EGYPTIAN, 1, N_("Basic Weapon: %s"),			N_("Khopesh"),				NULL, N_("Delay between slashes: %d") },
	{ UNIT_EGYPTIAN, 2, N_("Range Attack: %s"),			N_("Bow and Arrow"),		NULL, N_("Shot Delay: %d") },
	{ UNIT_EGYPTIAN, 3, N_("Power Attack: %s"),			N_("Ra Arrows"),			NULL, N_("Shot Delay: %d") },
	{ UNIT_GREEK,	  1, N_("Basic Weapon: %s"),			N_("Short Sword"),		NULL, N_("Delay between strokes: %d") },
	{ UNIT_JAPANESE, 1, N_("Basic Weapon: %s"),			N_("Katana"),				NULL, N_("Delay between strokes: %d") },
	{ UNIT_JAPANESE, 2, N_("Berserker Attack: %s"),		N_("Katana"),				NULL, N_("Stroke Delay: %d") },
	{ UNIT_MAYA,	  1, N_("Basic Weapon: %s"),			N_("Jaguar Fang Club"),	NULL, N_("Delay between strokes: %d") },
	{ UNIT_INDIAN,	  1, N_("Basic Weapon: %s"),			N_("Scimitar"),			NULL, N_("Delay between strokes: %d") },
	{ UNIT_INDIAN,	  3, N_("Berserker Attack: %s"),		N_("Scimitar"),			NULL, N_("Stroke Delay: %d") },
	{ UNIT_NORMAN,	  1, N_("Basic Weapon: %s"),			N_("Broadsword"),			NULL, N_("Delay between strokes: %d") },
	{ UNIT_NORMAN,	  2, N_("Range Weapon: %s"),			N_("Crossbow"),			NULL, N_("Delay between shots: %d") },
	{ UNIT_PERSIAN,  1, N_("Basic Weapon: %s"),			N_("Spear"),				NULL, N_("Delay between strokes: %d") },
	{ UNIT_PERSIAN,  2, N_("Basic Range Weapon: %s"),	N_("Bow and Arrow"),		NULL, N_("Shot Delay: %d") },
	{ UNIT_VIKING,	  1, N_("Basic Weapon: %s"),			N_("Heavy Axe"),			NULL, N_("Stroke Delay: %d") },
	{ UNIT_VIKING,	  2, N_("Berserker Attack: %s"),		N_("Heavy Axe"),
		N_("Lightning Axe will inflict greater damage on enemy units."), N_("Stroke Delay: %d") },
	{ UNIT_ZULU,	  1, N_("Basic Weapon: %s"),			N_("Assegai"),				NULL, N_("Delay between thrusts: %d") },
	{ UNIT_ZULU,	  2, N_("Range Weapon: %s"),			N_("Throwing Spear"),	NULL, N_("Delay between throws: %d") },
};

static const int ency_attack_array_size = sizeof(ency_attack_array) / sizeof(ency_attack_array[0]);

static const EncyDefense ency_defense_array[] =
{
	{ UNIT_GREEK,	N_("Basic Defense: Shield"), N_("The shield will completely block arrows from one direction only.") },
	{ UNIT_NORMAN, N_("Defense: Shield"), N_("Will block all arrows from one direction.") },
	{ UNIT_ZULU,	N_("Defense: Shielding against range attack when not throwing spear"), NULL },
};

static const int ency_defense_array_size = sizeof(ency_defense_array) / sizeof(ency_defense_array[0]);

//-------- Declare static functions ----------//

static const char* plural_name(const char* name);
static EncyLine*	 add_line(EncyLine* lineArray, int maxLine, int& lineCount, int indent);
static int			 power_delay(int consumePower);


//--------- Begin of function ency_text_count ---------//
//
// Return the no. of plates of a class.
//
int ency_text_count(int classId)
{
	int count=0;

	for( int i=0 ; i<ency_text_array_size ; i++ )
	{
		if( ency_text_array[i].class_id == classId )
			count++;
	}

	return count;
}
//---------- End of function ency_text_count ----------//


//--------- Begin of function ency_text ---------//
//
// Return the texts of a plate, NULL if there is no such plate.
//
// <int> classId  - ENCY_???
// <int> buttonId - position in the list of buttons of that class, from 1
//
const EncyText* ency_text(int classId, int buttonId)
{
	for( int i=0 ; i<ency_text_array_size ; i++ )
	{
		if( ency_text_array[i].class_id == classId && --buttonId == 0 )
			return ency_text_array+i;
	}

	return NULL;
}
//---------- End of function ency_text ----------//


//--------- Begin of function ency_text ---------//
//
// Return the texts of a plate, NULL if there is no such plate.
//
// <int>   classId - ENCY_???
// <char*> name    - file name of the plate, without extension
//
const EncyText* ency_text(int classId, const char* name)
{
	for( int i=0 ; i<ency_text_array_size ; i++ )
	{
		if( ency_text_array[i].class_id == classId && !strcmp(ency_text_array[i].name, name) )
			return ency_text_array+i;
	}

	return NULL;
}
//---------- End of function ency_text ----------//


//--------- Begin of function ency_title ---------//
//
// Return the translated name of a plate: the text of its button, and the
// heading painted on the plates of the Fryhtans.
//
const char* ency_title(const EncyText* encyText)
{
	if( !encyText )
		return "";

	switch( encyText->class_id )
	{
		case ENCY_PEOPLES:
		case ENCY_SEATS:
		case ENCY_WEAPONS:
			return plural_name(encyText->title);

		default:
			return _(encyText->title);
	}
}
//---------- End of function ency_title ----------//


//--------- Begin of function ency_button_title ---------//
//
// Return the translated name of a plate for its button. It is the same as
// ency_title(), unless the language has a shorter one: all the buttons of a list
// have the same letter, and a single long name makes it smaller.
//
const char* ency_button_title(const EncyText* encyText)
{
	if( encyText && !strcmp(encyText->title, "Tower of Science") )
	{
		// TRANSLATORS: Button of the encyclopedia, 134 pixels, about 17 letters. Leave it empty if the usual name fits
		const char* shortName = pgettext("Encyclopedia|Button", "Tower of Science");

		if( strcmp(shortName, encyText->title) )
			return shortName;
	}

	return ency_title(encyText);
}
//---------- End of function ency_button_title ----------//


//--------- Begin of function ency_class_title ---------//
//
// Return the translated name of a class.
//
const char* ency_class_title(int classId)
{
	if( classId<1 || classId>ENCY_CLASS_COUNT )
		return "";

	return _(class_title_array[classId-1]);
}
//---------- End of function ency_class_title ----------//


//--------- Begin of function ency_label ---------//
//
// Return the translated text of another button of the frame.
//
// <int> labelId - ENCY_LABEL_???
//
const char* ency_label(int labelId)
{
	if( labelId<0 || labelId>=ENCY_LABEL_COUNT )
		return "";

	return _(label_array[labelId]);
}
//---------- End of function ency_label ----------//


//--------- Begin of function ency_combat_lines ---------//
//
// Build the combat sheet of a plate with the numbers the game plays with.
//
// <EncyText*> encyText	 - the plate
// <EncyLine*> lineArray - where to put the lines
// <int>			maxLine	 - size of lineArray, ENCY_MAX_LINE is enough
//
// Return: the no. of lines, 0 if the plate has no combat sheet.
//
int ency_combat_lines(const EncyText* encyText, EncyLine* lineArray, int maxLine)
{
	if( !encyText || !encyText->unit_id )
		return 0;

	//--- the encyclopedia opens from the main menu, with no game data loaded ---//

	int deinitGameSet=0;
	int deinitUnitRes=0;

	if( !unit_res.init_flag )
	{
		if( !game_set.set_opened_flag )
		{
			game_set.open_set(1);
			deinitGameSet = 1;
		}

		unit_res.init();
		deinitUnitRes = 1;
	}

	UnitInfo* unitInfo = unit_res[encyText->unit_id];
	EncyLine* line;
	int		 lineCount=0;

	//-------------- attacks --------------//

	for( int i=0 ; i<ency_attack_array_size ; i++ )
	{
		const EncyAttack* encyAttack = ency_attack_array+i;

		if( encyAttack->unit_id != encyText->unit_id || encyAttack->attack_id > unitInfo->attack_count )
			continue;

		AttackInfo* attackInfo = unit_res.get_attack_info(unitInfo->first_attack+encyAttack->attack_id-1);

		if( (line = add_line(lineArray, maxLine, lineCount, 0)) )
			snprintf( line->text, EncyLine::TEXT_LEN+1, _(encyAttack->heading), _(encyAttack->weapon) );

		if( encyAttack->note && (line = add_line(lineArray, maxLine, lineCount, 1)) )
			snprintf( line->text, EncyLine::TEXT_LEN+1, "%s", _(encyAttack->note) );

		//--- base damage, and base plus pierce damage, as on the plates ---//

		if( (line = add_line(lineArray, maxLine, lineCount, 1)) )
		{
			if( attackInfo->pierce_damage )
			{
				snprintf( line->text, EncyLine::TEXT_LEN+1, _("Damage: %d - %d"), attackInfo->attack_damage,
					attackInfo->attack_damage+attackInfo->pierce_damage );
			}
			else
				snprintf( line->text, EncyLine::TEXT_LEN+1, _("Damage: %d"), attackInfo->attack_damage );
		}

		if( attackInfo->combat_level && (line = add_line(lineArray, maxLine, lineCount, 1)) )
			snprintf( line->text, EncyLine::TEXT_LEN+1, _("Combat Level required: %d"), attackInfo->combat_level );

		if( (line = add_line(lineArray, maxLine, lineCount, 1)) )
		{
			snprintf( line->text, EncyLine::TEXT_LEN+1, _(encyAttack->delay),
				attackInfo->consume_power ? power_delay(attackInfo->consume_power) : attackInfo->attack_delay );
		}
	}

	//-------------- defense --------------//

	for( int i=0 ; i<ency_defense_array_size ; i++ )
	{
		const EncyDefense* encyDefense = ency_defense_array+i;

		if( encyDefense->unit_id != encyText->unit_id )
			continue;

		if( (line = add_line(lineArray, maxLine, lineCount, 0)) )
			snprintf( line->text, EncyLine::TEXT_LEN+1, "%s", _(encyDefense->heading) );

		if( encyDefense->note && (line = add_line(lineArray, maxLine, lineCount, 1)) )
			snprintf( line->text, EncyLine::TEXT_LEN+1, "%s", _(encyDefense->note) );

		if( unitInfo->guard_combat_level && (line = add_line(lineArray, maxLine, lineCount, 1)) )
			snprintf( line->text, EncyLine::TEXT_LEN+1, _("Combat Level required: %d"), unitInfo->guard_combat_level );
	}

	//-------------------------------------//

	if( deinitUnitRes )
		unit_res.deinit();

	if( deinitGameSet )
		game_set.close_set();

	return lineCount;
}
//---------- End of function ency_combat_lines ----------//


//------- Begin of static function plural_name --------//
//
// Return the translated name of a people or a weapon in plural. In English some
// words do not change ("Chinese", "Cannon") and their msgid already belongs to
// the unit, which is singular in the other languages. If a catalog does not have
// the plural yet, use the singular.
//
static const char* plural_name(const char* name)
{
	const char* pluralName = name;

	if( !strcmp(name, "Chinese") )
		pluralName = pgettext("Encyclopedia|Plural", "Chinese");
	else if( !strcmp(name, "Japanese") )
		pluralName = pgettext("Encyclopedia|Plural", "Japanese");
	else if( !strcmp(name, "Maya") )
		pluralName = pgettext("Encyclopedia|Plural", "Maya");
	else if( !strcmp(name, "Cannon") )
		pluralName = pgettext("Encyclopedia|Plural", "Cannon");

	return strcmp(pluralName, name) ? pluralName : _(name);
}
//-------- End of static function plural_name ---------//


//------- Begin of static function add_line --------//
//
// Return the next line of a combat sheet to fill, NULL if there is no room left.
//
static EncyLine* add_line(EncyLine* lineArray, int maxLine, int& lineCount, int indent)
{
	if( lineCount >= maxLine )
		return NULL;

	EncyLine* line = lineArray + lineCount++;

	line->indent = indent;
	line->text[0] = 0;

	return line;
}
//-------- End of static function add_line ---------//


//------- Begin of static function power_delay --------//
//
// A power attack waits until the unit has recovered the power it consumed. That
// is the delay on the plates, in frames like attack_delay: 45 of power are 90
// frames, 60 are 120.
//
static int power_delay(int consumePower)
{
	return consumePower * FRAMES_PER_DAY / POWER_PER_DAY;
}
//-------- End of static function power_delay ---------//
