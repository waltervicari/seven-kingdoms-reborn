// Los métodos de dibujo que nombran las tablas virtuales de las unidades, los edificios y los proyectiles. GPL-3.0-or-later.
//
// La biblioteca se enlaza sin los archivos de pantalla del juego (PANTALLA, en herramientas/frontera.py), pero la tabla de cada
// clase necesita que sus métodos virtuales existan, aunque ninguna regla los llame. Si alguna vez falta uno al enlazar
// ("undefined reference to `X::draw()'"), es que juego/ tiene un método de dibujo nuevo: va acá. Si lo que falta es otra cosa, una
// regla o el puente están usando la pantalla: ver docs/analisis/01, sección 7.
#include "interno.h"

#include <ALL.h>
#include <OBULLET.h>
#include <OB_FLAME.h>
#include <OB_PROJ.h>
#include <OFIRM.h>
#include <OF_BASE.h>
#include <OF_CAMP.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_INN.h>
#include <OF_MARK.h>
#include <OF_MINE.h>
#include <OF_MONS.h>
#include <OF_RESE.h>
#include <OF_WAR.h>
#include <OSPRITE.h>
#include <OUNIT.h>
#include <OU_CARA.h>
#include <OU_GOD.h>
#include <OU_MARI.h>

#define NO_HAY		{ sim_falla("la simulación llamó a %s, que es de la pantalla", __PRETTY_FUNCTION__); }

void Sprite::draw() NO_HAY
char Bullet::display_layer() NO_HAY
char BulletFlame::display_layer() NO_HAY
char Projectile::display_layer() NO_HAY
void Projectile::draw() NO_HAY

void Unit::draw() NO_HAY
void Unit::draw_outlined() NO_HAY
void Unit::disp_info(int) NO_HAY
void Unit::detect_info() NO_HAY
void Unit::disp_unit_profile(int, int) NO_HAY
int  Unit::detect_unit_profile() NO_HAY
bool Unit::is_in_build_menu() NO_HAY
void UnitMarine::draw() NO_HAY
void UnitMarine::draw_outlined() NO_HAY

void Firm::draw(int) NO_HAY
void Firm::draw_full_size(int) NO_HAY
void Firm::draw_frame(int, int) NO_HAY
void FirmFactory::draw(int) NO_HAY
void FirmMarket::draw(int) NO_HAY
void FirmMine::draw(int) NO_HAY

#define PANEL_DE_UNIDAD(Clase)		\
	void Clase::disp_info(int) NO_HAY		\
	void Clase::detect_info() NO_HAY		\
	bool Clase::is_in_build_menu() NO_HAY

PANEL_DE_UNIDAD(UnitCaravan)
PANEL_DE_UNIDAD(UnitGod)
PANEL_DE_UNIDAD(UnitMarine)

#define PANEL_DE_EDIFICIO(Clase)	\
	void Clase::put_info(int) NO_HAY		\
	int  Clase::detect_info() NO_HAY

PANEL_DE_EDIFICIO(FirmBase)
PANEL_DE_EDIFICIO(FirmCamp)
PANEL_DE_EDIFICIO(FirmFactory)
PANEL_DE_EDIFICIO(FirmHarbor)
PANEL_DE_EDIFICIO(FirmInn)
PANEL_DE_EDIFICIO(FirmMarket)
PANEL_DE_EDIFICIO(FirmMine)
PANEL_DE_EDIFICIO(FirmMonster)
PANEL_DE_EDIFICIO(FirmResearch)
PANEL_DE_EDIFICIO(FirmWar)
