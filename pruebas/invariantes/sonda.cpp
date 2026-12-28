// Comprobador de reglas del juego (7k-moderno, GPL-2.0-or-later).
// Se enlaza con los .o ya compilados usando --wrap: no toca juego/. Lo arma y corre "./sk probar invariantes".
// Qué significa cada código de falla (T1, L2, C1...): docs/analisis/04-reglas-ia-y-economia.md, sección 4.
// Variables: ANIOS (cuántos años jugar), DIF (dificultad 0-4), CADA (días entre revisiones), SALIDA (archivo),
// AZAR=n (consume un número al azar el día n: sirve para comprobar que la prueba de simulación lo detecta).
#include <ALL.h>
#include <gettext.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <map>
#include <string>
#include <OCONFIG.h>
#include <OCRC_STO.h>
#include <OFIRMALL.h>
#include <OGAME.h>
#include <OGODRES.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <OREBEL.h>
#include <OSITE.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNITALL.h>
#include <OBATTLE.h>
#include <OFIRMRES.h>
#include <OUNITRES.h>
#include <OTALKRES.h>
#include <OF_MONS.h>
#include <OU_GOD.h>
#include <ORAWRES.h>

static std::map<std::string,int> fallas;
static std::map<std::string,std::string> ejemplo;
static FILE *out;
#define CHK(id, cond, ...) do{ if(!(cond)){ if(!fallas[id]++){ char zz_[300]; snprintf(zz_,300,__VA_ARGS__); char yy_[360]; \
  snprintf(yy_,360,"%d-%02d-%02d %s",info.game_year,info.game_month,info.game_day,zz_); ejemplo[id]=yy_; } } }while(0)

static double mx[20]; // maximos observados
static double prevCash[MAX_NATION+1], prevCur[MAX_NATION+1], prevFood[MAX_NATION+1], prevFoodCh[MAX_NATION+1];
static int    prevYear[MAX_NATION+1], prevSetup[MAX_NATION+1];
static int maxSpies, maxGods, maxRebel, taxTwice, dias, tratos, alianzas, guerras;
static double calidadMax, calidadMin=1e9;

static uint64_t hash_estado()
{
	crc_store.record_all();
	const unsigned char *d=(const unsigned char*)crc_store.all_crc.queue_buf;
	uint64_t h=14695981039346656037ULL;
	for(int i=0;i<crc_store.all_crc.length();i++){ h^=d[i]; h*=1099511628211ULL; }
	return h;
}

static int link_town(Firm*f,int t){ for(int i=0;i<f->linked_town_count;i++) if(f->linked_town_array[i]==t) return i+1; return 0; }
static int link_firm(Town*t,int f){ for(int i=0;i<t->linked_firm_count;i++) if(t->linked_firm_array[i]==f) return i+1; return 0; }

static void revisar()
{
	int i,j,k;
	int humanos[MAX_NATION+1]; memset(humanos,0,sizeof(humanos));
	// ---- pueblos ----
	for(i=1;i<=town_array.size();i++)
	{
		if(town_array.is_deleted(i)) continue;
		Town*t=town_array[i];
		int sp=0,sj=0; short emp[MAX_RACE]; memset(emp,0,sizeof(emp)); short esp[MAX_RACE]; memset(esp,0,sizeof(esp));
		for(j=0;j<MAX_RACE;j++)
		{
			sp+=t->race_pop_array[j]; sj+=t->jobless_race_pop_array[j];
			CHK("T2_jobless<=pop", t->jobless_race_pop_array[j]>=0 && t->jobless_race_pop_array[j]<=t->race_pop_array[j],"town %d raza %d jobless %d pop %d",i,j+1,t->jobless_race_pop_array[j],t->race_pop_array[j]);
			CHK("T3_lealtad0-100", t->race_loyalty_array[j]>=0 && t->race_loyalty_array[j]<=100,"town %d %f",i,t->race_loyalty_array[j]);
			if(!t->nation_recno) for(k=0;k<MAX_NATION;k++)
				CHK("T4_resist<=100", t->race_resistance_array[j][k]<=100,"town %d %f",i,t->race_resistance_array[j][k]);
		}
		CHK("T1_pop=suma", sp==t->population && sj==t->jobless_population,"town %d pop %d suma %d jobless %d suma %d",i,t->population,sp,t->jobless_population,sj);
		CHK("T1_pop<=60", t->population>=0 && t->population<=MAX_TOWN_POPULATION,"town %d pop %d",i,t->population);
		if(t->nation_recno && t->population){ if(t->quality_of_life>calidadMax) calidadMax=t->quality_of_life; if(t->quality_of_life<calidadMin) calidadMin=t->quality_of_life; }
		for(j=0;j<t->linked_firm_count;j++)
		{
			int fr=t->linked_firm_array[j];
			CHK("L1_enlace_firma_viva", !firm_array.is_deleted(fr),"town %d -> firm %d",i,fr);
			if(firm_array.is_deleted(fr)) continue;
			Firm*f=firm_array[fr];
			int b=link_town(f,i);
			CHK("L2_enlace_simetrico", b,"town %d -> firm %d sin vuelta",i,fr);
			// estados complementarios: LINK_ED de un lado == LINK_DE del otro
			if(b){ int a=t->linked_firm_enable_array[j], c=f->linked_town_enable_array[b-1]; int inv=((a&1)<<1)|((a&2)>>1);
				CHK("L3_estado_enlace_espejo", inv==c,"town %d(%d) firm %d(%d) id %d",i,a,fr,c,f->firm_id); }
			if(f->overseer_recno && f->overseer_town_recno==i) emp[unit_array[f->overseer_recno]->race_id-1]++;
			for(k=0;k<f->worker_count;k++) if(f->worker_array[k].town_recno==i) emp[f->worker_array[k].race_id-1]++;
		}
		for(j=0;j<MAX_RACE;j++)
			CHK("T5_empleo_cuadra", emp[j]+t->jobless_race_pop_array[j]==t->race_pop_array[j],"town %d raza %d empleados %d jobless %d pop %d",i,j+1,emp[j],t->jobless_race_pop_array[j],t->race_pop_array[j]);
		for(k=1;k<=spy_array.size();k++){ if(spy_array.is_deleted(k)) continue; Spy*s=spy_array[k]; if(s->spy_place==SPY_TOWN&&s->spy_place_para==i) esp[s->race_id-1]++; }
		for(j=0;j<MAX_RACE;j++) CHK("T6_espias_pueblo", esp[j]==t->race_spy_count_array[j],"town %d raza %d real %d contado %d",i,j+1,esp[j],t->race_spy_count_array[j]);
		CHK("T7_nacion_viva", !t->nation_recno || !nation_array.is_deleted(t->nation_recno),"town %d nacion %d",i,t->nation_recno);
		if(t->train_unit_recno){ int u=t->train_unit_recno; CHK("T8_aprendiz", !unit_array.is_truly_deleted(u) && unit_array[u]->unit_mode==UNIT_MODE_UNDER_TRAINING && unit_array[u]->unit_mode_para==i,"town %d unit %d",i,u); }
	}
	// ---- edificios ----
	for(i=1;i<=firm_array.size();i++)
	{
		if(firm_array.is_deleted(i)) continue;
		Firm*f=firm_array[i];
		CHK("F1_vida", f->hit_points>=0 && f->hit_points<=f->max_hit_points+0.01,"firm %d id %d hp %f/%f",i,f->firm_id,f->hit_points,f->max_hit_points);
		CHK("F2_trabajadores<=8", f->firm_id==FIRM_MONSTER || (f->worker_count>=0 && f->worker_count<=MAX_WORKER),"firm %d %d",i,f->worker_count);
		CHK("F3_nacion_viva", f->firm_id==FIRM_MONSTER ? !f->nation_recno : (f->nation_recno && !nation_array.is_deleted(f->nation_recno)),"firm %d id %d nacion %d",i,f->firm_id,f->nation_recno);
		if(f->firm_id!=FIRM_MONSTER) CHK("F4_productividad", f->productivity>=0 && f->productivity<=100.01,"firm %d id %d %f",i,f->firm_id,f->productivity);
		if(f->overseer_recno)
		{
			CHK("F5_jefe_vivo", !unit_array.is_deleted(f->overseer_recno),"firm %d jefe %d",i,f->overseer_recno);
			if(!unit_array.is_deleted(f->overseer_recno)){ Unit*u=unit_array[f->overseer_recno];
				CHK("F6_jefe_rango", u->rank_id==RANK_GENERAL||u->rank_id==RANK_KING,"firm %d rango %d",i,u->rank_id);
				CHK("F7_jefe_misma_nacion", u->nation_recno==f->nation_recno,"firm %d(%d) jefe %d",i,f->nation_recno,u->nation_recno);
				CHK("F8_jefe_modo", u->unit_mode==UNIT_MODE_OVERSEE && u->unit_mode_para==i,"firm %d modo %d",i,u->unit_mode); }
		}
		for(k=0;k<f->worker_count && f->worker_array;k++)
		{
			Worker*w=f->worker_array+k;
			CHK("F9_obrero_rangos", w->skill_level>=0&&w->skill_level<=100&&w->combat_level>=0&&w->combat_level<=100&&w->hit_points>=0&&w->hit_points<=w->max_hit_points(),"firm %d id %d obrero %d skill %d combat %d hp %d/%d",i,f->firm_id,k,w->skill_level,w->combat_level,w->hit_points,w->max_hit_points());
			if(f->nation_recno && (f->firm_id==FIRM_CAMP||f->firm_id==FIRM_BASE) && w->race_id) humanos[f->nation_recno]++;
		}
		if(f->firm_id==FIRM_MINE){ FirmMine*m=(FirmMine*)f; CHK("E1_mina_stock", m->stock_qty>=0&&m->stock_qty<=m->max_stock_qty+0.01&&m->reserve_qty>=0,"mina %d stock %f/%f reserva %f",i,m->stock_qty,m->max_stock_qty,m->reserve_qty); }
		if(f->firm_id==FIRM_FACTORY){ FirmFactory*m=(FirmFactory*)f; CHK("E2_fabrica_stock", m->stock_qty>=0&&m->stock_qty<=m->max_stock_qty+0.01&&m->raw_stock_qty>=0&&m->raw_stock_qty<=m->max_raw_stock_qty+0.01,"fabrica %d prod %f/%f mat %f/%f",i,m->stock_qty,m->max_stock_qty,m->raw_stock_qty,m->max_raw_stock_qty); }
		if(f->firm_id==FIRM_MARKET){ FirmMarket*m=(FirmMarket*)f; for(k=0;k<MAX_MARKET_GOODS;k++){ MarketGoods*g=m->market_goods_array+k;
			CHK("E3_mercado_stock", g->stock_qty>=-0.001&&g->stock_qty<=m->max_stock_qty+0.01,"mercado %d stock %f/%f",i,g->stock_qty,m->max_stock_qty);
			CHK("E4_ranura_excluyente", !(g->raw_id&&g->product_raw_id),"mercado %d raw %d prod %d",i,g->raw_id,g->product_raw_id); } }
		if(f->firm_id==FIRM_BASE){ FirmBase*b=(FirmBase*)f; CHK("G1_rezos0-400", b->pray_points>=0&&b->pray_points<=MAX_PRAY_POINTS,"base %d %f",i,b->pray_points);
			CHK("G2_base_conocida", nation_array[f->nation_recno]->know_base_array[f->race_id-1]||nation_array[f->nation_recno]->base_count_array[f->race_id-1],"base %d raza %d",i,f->race_id); }
		if(f->firm_id==FIRM_INN) CHK("F10_posada<=6", ((FirmInn*)f)->inn_unit_count>=0&&((FirmInn*)f)->inn_unit_count<=MAX_INN_UNIT,"posada %d %d",i,((FirmInn*)f)->inn_unit_count);
		if(f->firm_id==FIRM_MONSTER){ FirmMonster*m=(FirmMonster*)f; CHK("M1_guarida<=8", m->monster_general_count>=0&&m->monster_general_count<=MAX_MONSTER_GENERAL_IN_FIRM,"guarida %d %d",i,m->monster_general_count);
			for(k=0;k<m->monster_general_count;k++) CHK("M2_soldados<=8", m->monster_general_array[k].soldier_count<=MAX_SOLDIER_PER_GENERAL,"guarida %d %d",i,m->monster_general_array[k].soldier_count); }
	}
	// ---- unidades ----
	int dioses=0, barcos=0;
	for(i=1;i<=unit_array.size();i++)
	{
		if(unit_array.is_deleted(i)) continue;
		Unit*u=unit_array[i];
		UnitInfo*ui=unit_res[u->unit_id];
		if(ui->unit_class==UNIT_CLASS_GOD) dioses++;
		CHK("U1_vida", u->hit_points>=0 && (ui->unit_class==UNIT_CLASS_GOD||u->hit_points<=u->max_hit_points+0.01),"unit %d id %d hp %f/%d",i,u->unit_id,u->hit_points,(int)u->max_hit_points);
		CHK("U2_combate", ui->unit_class==UNIT_CLASS_GOD || (u->skill.combat_level>=0&&u->skill.combat_level<=100),"unit %d id %d combate %d",i,u->unit_id,u->skill.combat_level);
		CHK("U3_habilidad", u->skill.skill_level>=0&&u->skill.skill_level<=100,"unit %d id %d %d",i,u->unit_id,u->skill.skill_level);
		CHK("U4_lealtad", u->loyalty>=0&&u->loyalty<=100,"unit %d %d",i,u->loyalty);
		CHK("U5_nacion_viva", !u->nation_recno||!nation_array.is_deleted(u->nation_recno),"unit %d nacion %d",i,u->nation_recno);
		if(u->leader_unit_recno){ CHK("U6_lider_vivo", !unit_array.is_truly_deleted(u->leader_unit_recno),"unit %d lider %d",i,u->leader_unit_recno);
			if(!unit_array.is_truly_deleted(u->leader_unit_recno)){ Unit*l=unit_array[u->leader_unit_recno];
				if(u->nation_recno) CHK("U7_lider_rango", l->rank_id==RANK_GENERAL||l->rank_id==RANK_KING,"unit %d lider %d rango %d",i,u->leader_unit_recno,l->rank_id);
				CHK("U8_lider_misma_nacion", l->nation_recno==u->nation_recno,"unit %d(%d) lider %d(%d)",i,u->nation_recno,u->leader_unit_recno,l->nation_recno); } }
		if(u->rank_id==RANK_KING && u->nation_recno) CHK("U9_rey_unico", nation_array[u->nation_recno]->king_unit_recno==i,"unit %d rey de %d, registrado %d",i,u->nation_recno,nation_array[u->nation_recno]->king_unit_recno);
		if(u->unit_mode==UNIT_MODE_REBEL) CHK("U10_rebelde_indep", !u->nation_recno && !u->spy_recno,"unit %d nacion %d espia %d",i,u->nation_recno,u->spy_recno);
		if(u->spy_recno){ CHK("S1_espia_vivo", !spy_array.is_deleted(u->spy_recno),"unit %d",i);
			if(!spy_array.is_deleted(u->spy_recno)) CHK("S2_espia_capa", spy_array[u->spy_recno]->cloaked_nation_recno==u->nation_recno,"unit %d nac %d capa %d",i,u->nation_recno,spy_array[u->spy_recno]->cloaked_nation_recno); }
		if(u->unit_id==UNIT_CARAVAN){ UnitCaravan*c=(UnitCaravan*)u; int q=0; for(k=0;k<MAX_RAW;k++){ q+=c->raw_qty_array[k]; CHK("E5_carga>=0",c->raw_qty_array[k]>=0,"carav %d",i);} for(k=0;k<MAX_PRODUCT;k++){ q+=c->product_raw_qty_array[k]; CHK("E5_carga>=0",c->product_raw_qty_array[k]>=0,"carav %d",i);} if(q>mx[0]) mx[0]=q; }
		if(ui->unit_class==UNIT_CLASS_SHIP) { UnitMarine*c=(UnitMarine*)u; barcos++; CHK("E6_barco<=9", c->unit_count>=0&&c->unit_count<=MAX_UNIT_IN_SHIP,"barco %d %d",i,c->unit_count); }
	}
	for(i=1;i<=unit_array.size();i++){ if(unit_array.is_truly_deleted(i)) continue; Unit*u=(Unit*)unit_array.get_ptr(i); if(!u) continue; if(u->nation_recno&&u->race_id&&u->rank_id!=RANK_KING) humanos[u->nation_recno]++; }
	if(dioses>maxGods) maxGods=dioses;
	if(barcos>mx[1]) mx[1]=barcos;
	// ---- naciones ----
	int vivas=0;
	for(i=1;i<=nation_array.size();i++)
	{
		if(nation_array.is_deleted(i)){ prevYear[i]=0; continue; }
		Nation*n=nation_array[i]; vivas++;
		CHK("N1_reputacion", n->reputation>=-100&&n->reputation<=100,"nacion %d %f",i,n->reputation);
		CHK("N2_rey", !n->king_unit_recno || (!unit_array.is_truly_deleted(n->king_unit_recno)&&unit_array[n->king_unit_recno]->rank_id==RANK_KING&&unit_array[n->king_unit_recno]->nation_recno==i),"nacion %d rey %d",i,n->king_unit_recno);
		CHK("N3_consigo_misma_alianza", n->get_relation_status(i)==NATION_ALLIANCE,"nacion %d %d",i,n->get_relation_status(i));
		CHK("N4_humanos_cuadra", n->total_human_count==humanos[i],"nacion %d contador %d real %d",i,n->total_human_count,humanos[i]);
		for(j=1;j<=nation_array.size();j++){ if(j==i||nation_array.is_deleted(j)) continue; Nation*m=nation_array[j];
			CHK("D1_relacion_simetrica", n->get_relation_status(j)==m->get_relation_status(i),"%d-%d %d/%d",i,j,n->get_relation_status(j),m->get_relation_status(i));
			CHK("D2_status_duplicado", n->get_relation(j)->status==n->get_relation_status(j),"%d-%d",i,j);
			CHK("D3_comercio_simetrico", n->get_relation(j)->trade_treaty==m->get_relation(i)->trade_treaty,"%d-%d",i,j);
			CHK("D4_alianza=>comercio", n->get_relation_status(j)!=NATION_ALLIANCE||n->get_relation(j)->trade_treaty,"%d-%d",i,j);
			CHK("D5_guerra=>sin_comercio", n->get_relation_status(j)!=NATION_HOSTILE||!n->get_relation(j)->trade_treaty,"%d-%d",i,j);
			CHK("D6_nivel0-100", n->get_relation(j)->ai_relation_level>=0&&n->get_relation(j)->ai_relation_level<=100,"%d-%d %d",i,j,n->get_relation(j)->ai_relation_level);
			if(i<j){ if(n->get_relation_status(j)==NATION_ALLIANCE) alianzas++; if(n->get_relation_status(j)==NATION_HOSTILE) guerras++; if(n->get_relation(j)->trade_treaty) tratos++; } }
		for(j=1;j<=tech_res.tech_count;j++) CHK("R1_tecnologia", tech_res[j]->get_nation_tech_level(i)>=0&&tech_res[j]->get_nation_tech_level(i)<=tech_res[j]->max_tech_level,"nacion %d tec %d nivel %d",i,j,tech_res[j]->get_nation_tech_level(i));
		// contabilidad
		if(prevYear[i])
		{
			double dp = prevYear[i]==info.game_year ? n->cur_year_profit-prevCur[i] : n->cur_year_profit+n->last_year_profit-prevCur[i];
			CHK("C1_caja=ingresos-gastos", fabs((n->cash-prevCash[i])-dp)<0.5+fabs(n->cash)*1e-4,"nacion %d dcaja %f dganancia %f caja %.1f ganancia_anio %.1f",i,n->cash-prevCash[i],dp,n->cash,n->cur_year_profit);
			double df = prevYear[i]==info.game_year ? n->cur_year_food_change-prevFoodCh[i] : n->cur_year_food_change+n->last_year_food_change-prevFoodCh[i];
			CHK("C2_comida=prod-consumo", fabs((n->food-prevFood[i])-df)<0.5+fabs(n->food)*1e-4,"nacion %d dcomida %f d %f",i,n->food-prevFood[i],df);
		}
		prevYear[i]=info.game_year; prevCash[i]=n->cash; prevCur[i]=n->cur_year_profit; prevFood[i]=n->food; prevFoodCh[i]=n->cur_year_food_change;
		if(n->cash<mx[2]) mx[2]=n->cash;
		if(n->food<mx[3]) mx[3]=n->food;
	}
	CHK("N5_cuenta_naciones", vivas==nation_array.nation_count && vivas<=MAX_NATION,"vivas %d contador %d",vivas,nation_array.nation_count);
	// ---- espias ----
	int ne=0;
	for(i=1;i<=spy_array.size();i++)
	{
		if(spy_array.is_deleted(i)) continue; ne++;
		Spy*s=spy_array[i];
		CHK("S3_espia_rangos", s->spy_skill>=0&&s->spy_skill<=100&&s->spy_loyalty>=0&&s->spy_loyalty<=100,"espia %d skill %d lealtad %d",i,s->spy_skill,s->spy_loyalty);
		CHK("S4_espia_nacion_viva", s->true_nation_recno && !nation_array.is_deleted(s->true_nation_recno),"espia %d de %d",i,s->true_nation_recno);
		if(s->spy_place==SPY_TOWN) CHK("S5_lugar", !town_array.is_deleted(s->spy_place_para)&&town_array[s->spy_place_para]->nation_recno==s->cloaked_nation_recno,"espia %d pueblo %d",i,s->spy_place_para);
		if(s->spy_place==SPY_FIRM) CHK("S5_lugar", !firm_array.is_deleted(s->spy_place_para),"espia %d edificio %d",i,s->spy_place_para);
	}
	if(ne>maxSpies) maxSpies=ne;
	int nr=0; for(i=1;i<=rebel_array.size();i++) if(!rebel_array.is_deleted(i)) nr++;
	if(nr>maxRebel) maxRebel=nr;
}

static void resumen(const char*tag)
{
	int pob=0,poi=0,nt=0,ni=0,tip[MAX_FIRM_TYPE+1]; memset(tip,0,sizeof(tip)); double loy=0;
	for(int i=1;i<=town_array.size();i++){ if(town_array.is_deleted(i)) continue; Town*t=town_array[i]; if(t->nation_recno){pob+=t->population;nt++; loy+=t->average_loyalty();} else {poi+=t->population;ni++;} }
	for(int i=1;i<=firm_array.size();i++) if(!firm_array.is_deleted(i)) tip[firm_array[i]->firm_id]++;
	int nu=0; for(int i=1;i<=unit_array.size();i++) if(!unit_array.is_deleted(i)) nu++;
	double caja=0,com=0,rep=0; int nn=0; int baj=0,civ=0,edi=0;
	for(int i=1;i<=nation_array.size();i++){ if(nation_array.is_deleted(i)) continue; Nation*n=nation_array[i]; nn++; caja+=n->cash; com+=n->food; rep+=n->reputation; baj+=n->own_soldier_killed; civ+=n->own_civilian_killed; edi+=n->own_firm_destroyed; }
	fprintf(out,"%s %04d-%02d-%02d cuadro=%u hash=%016llx nac=%d pueblos=%d+%d pob=%d+%d leal=%.0f caja=%.0f comida=%.0f rep=%.0f uni=%d bajas=%d/%d/%d firmas:",tag,info.game_year,info.game_month,info.game_day,(unsigned)sys.frame_count,(unsigned long long)hash_estado(),nn,nt,ni,pob,poi,nt?loy/nt:0,nn?caja/nn:0,nn?com/nn:0,nn?rep/nn:0,nu,baj,civ,edi);
	for(int i=1;i<=MAX_FIRM_TYPE;i++) fprintf(out," %d",tip[i]);
	fprintf(out,"\n");
}

extern "C" void __real__ZN4Town8next_dayEv(Town*);
static std::map<int,int> vistas; static int vFecha=0; static long nd1=0, nd2=0, ene1=0, ene2=0;
extern "C" void __wrap__ZN4Town8next_dayEv(Town*t)
{
	if(info.game_date!=vFecha){ for(auto&k:vistas){ if(k.second==1) nd1++; else nd2++; } vistas.clear(); vFecha=info.game_date; }
	int c=++vistas[t->town_recno];
	if(info.game_month==1&&info.game_day==1&&t->nation_recno){ if(c==1) ene1++; else ene2++; }
	__real__ZN4Town8next_dayEv(t);
}
extern "C" void __real__ZN3Sys7processEv(Sys*);
extern "C" void __wrap__ZN3Sys7processEv(Sys*self)
{
	static int n=0; static FILE*f=getenv("CUADROS")?fopen(getenv("CUADROS"),"w"):NULL;
	__real__ZN3Sys7processEv(self);
	n++; if(f&&(n==1||n%100==0)){ fprintf(f,"%d %04d-%02d-%02d %d %016llx\n",n,info.game_year,info.game_month,info.game_day,(int)misc.get_random_seed(),(unsigned long long)hash_estado()); fflush(f); }
}
extern "C" void __real__ZN4Info8next_dayEv(Info*);
extern "C" void __wrap__ZN4Info8next_dayEv(Info*self)
{
	static int y0=0, maxY=atoi(getenv("ANIOS")?getenv("ANIOS"):"0"), cada=getenv("CADA")?atoi(getenv("CADA")):5;
	int y=self->game_year, m=self->game_month;
	__real__ZN4Info8next_dayEv(self);
	if(!y0) y0=self->game_year;
	dias++;
	if(getenv("AZAR") && dias==atoi(getenv("AZAR"))) { misc.unlock_seed(); misc.random(2); }
	if(sys.signal_exit_flag) return;
	if(dias%cada==0) revisar();
	if(getenv("MENSUAL") && self->game_month!=m) resumen("MES");
	if(self->game_year!=y) resumen("ANIO");
	if(maxY && self->game_year-y0>=maxY && self->game_month==1 && self->game_day>=2) sys.signal_exit_flag=1;
}

extern "C" void __real__ZN6Battle3runEP13NewNationParai(Battle*,NewNationPara*,int);
extern "C" void __wrap__ZN6Battle3runEP13NewNationParai(Battle*self,NewNationPara*p,int n)
{
	out=fopen(getenv("SALIDA")?getenv("SALIDA"):"/dev/stdout","w");
	config.default_game_setting();
	if(getenv("DIF")) config.change_difficulty(atoi(getenv("DIF")));
	if(getenv("MONST")) config.goal_destroy_monster=1;
	mx[2]=mx[3]=1e9;
	__real__ZN6Battle3runEP13NewNationParai(self,p,n);
	resumen("FIN"); fprintf(out,"IDIOMA %s\n",_("King"));
	fprintf(out,"MAX carga_carav=%.0f barcos=%.0f caja_min=%.0f comida_min=%.0f espias=%d dioses=%d rebeldes=%d calidad=%.0f..%.0f alianzas=%d guerras=%d tratos=%d dias=%d salida=%d\n",mx[0],mx[1],mx[2],mx[3],maxSpies,maxGods,maxRebel,calidadMin,calidadMax,alianzas,guerras,tratos,dias,sys.signal_exit_flag);
	fprintf(out,"DOBLE town::next_day fechas con 1 pasada=%ld con 2=%ld | 1/ene cobros simples=%ld dobles=%ld\n",nd1,nd2,ene1,ene2);
	for(auto&k:fallas) if(k.second) fprintf(out,"FALLA %s x%d  1a: %s\n",k.first.c_str(),k.second,ejemplo[k.first].c_str());
	fclose(out);
}
