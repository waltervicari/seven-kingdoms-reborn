// La conexión con el servidor de la sala (servidor/sala), para probar_sim: en el juego la lleva Godot (guiones/interfaz/internet.gd). Sin TLS: es para
// el servidor de esta misma PC. Sólo en Linux. GPL-3.0-or-later.
#pragma once
#include <atomic>
#include <deque>
#include <functional>
#include <mutex>
#include <netdb.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <sys/socket.h>
#include <thread>

struct PorInternet
{
	const SimApi *sim;
	std::string puerto, sala, ficha, nombre = "La de Ana";
	int yo = 0;
	bool entra = false, abierta = false;		// con la partida empezada, y dejarla para que entren así
	std::string la_clave;
	int cae = -1, demora = 0;		// demora: milisegundos de ida más vuelta, como si el servidor estuviera lejos
	std::deque<std::pair<double, std::string>> en_camino;
	std::string junto;
	FILE *graba = NULL;		// lo que llega, para repetirlo cambiado: ver entrada_rota() en probar_sim.cpp
	std::atomic<bool> termina { false }, cortar { false }, morir { false };
	int mandados_del_juego = 0;
	std::atomic<int> mandados { 0 }, cortes { 0 }, avisar_lugares { -1 };
	std::thread hilo;

	~PorInternet() { cerrar(); }

	void crudo(const std::string &s)
	{
		for( size_t van = 0; van < s.size(); )
		{
			ssize_t n = ::send(cae, s.data() + van, s.size() - van, MSG_NOSIGNAL);
			if( n <= 0 )
				return;
			van += n;
		}
	}

	void mandar(int clase, const std::string &s)
	{
		std::string t(1, char(0x80 | clase));
		if( s.size() < 126 )
			t += char(0x80 | s.size());
		else if( s.size() < 65536 )
			t += char(0x80 | 126), t += char(s.size() >> 8), t += char(s.size());
		else
			t += char(0x80 | 127), t += std::string(4, 0), t += char(s.size() >> 24), t += char(s.size() >> 16), t += char(s.size() >> 8), t += char(s.size());
		t += std::string(4, 0);		// la máscara, toda en cero
		crudo(t + s);
		mandados++;
	}

	void decir(const std::string &s) { mandar(1, s); }

	// Lo de la sala va por TCP y hacia afuera: cualquier otro enchufe sobra
	static bool abre_un_puerto()
	{
		for( int f = 3, clase; f < 256; f++ )
		{
			socklen_t mide = sizeof(clase);
			if( !getsockopt(f, SOL_SOCKET, SO_TYPE, &clase, &mide) && clase == SOCK_DGRAM )
				return true;
		}
		return false;
	}

	// Lo que se dice en la sala (MpStructChatMsg) viaja en lugares de largo fijo: después de cada texto, todo tiene que ser cero
	static bool lleva_restos(const char *p, size_t n)
	{
		static const char charla[] = "\x17\x00\x5a\x1f";
		std::string s(p, n);
		for( size_t a = 0; (a = s.find(std::string(charla, 4), a)) != std::string::npos && a + 132 <= n; a += 132 )
			for( auto q : { std::make_pair(4, 65), std::make_pair(69, 63) } )
				for( size_t i = a + q.first + strnlen(p + a + q.first, q.second); i < a + q.first + q.second; i++ )
					if( p[i] )
						return true;
		return false;
	}

	// 1 texto, 2 datos, 0 nada todavía, -1 se cortó
	int oir(std::string &s)
	{
		for( ;; )
		{
			const unsigned char *p = (const unsigned char *) junto.data();
			size_t largo = junto.size() > 1 ? p[1] & 127 : 0, cabeza = 2;
			if( largo == 126 && junto.size() >= 4 ) largo = p[2] << 8 | p[3], cabeza = 4;
			else if( largo == 127 && junto.size() >= 10 ) largo = size_t(p[6]) << 24 | p[7] << 16 | p[8] << 8 | p[9], cabeza = 10;
			else if( largo > 125 ) largo = 1 << 30;
			if( junto.size() >= 2 && junto.size() >= cabeza + largo )
			{
				int clase = p[0] & 15;
				s = junto.substr(cabeza, largo);
				junto.erase(0, cabeza + largo);
				if( clase == 8 ) return -1;
				if( clase == 9 ) { mandar(10, s); continue; }
				if( clase == 1 || clase == 2 ) return clase;
				continue;
			}
			pollfd f = { cae, POLLIN, 0 };
			if( poll(&f, 1, 2) <= 0 )
				return 0;
			char b[65536];
			ssize_t n = recv(cae, b, sizeof(b), 0);
			if( n <= 0 )
				return -1;
			junto.append(b, n);
		}
	}

	bool enchufar()
	{
		sockaddr_in a = {};
		a.sin_family = AF_INET, a.sin_port = htons(atoi(puerto.c_str())), a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
		cae = socket(AF_INET, SOCK_STREAM, 0);
		int uno = 1;
		setsockopt(cae, IPPROTO_TCP, TCP_NODELAY, &uno, sizeof(uno));
		junto.clear();
		if( connect(cae, (sockaddr *) &a, sizeof(a)) )
			return false;
		crudo("GET /sala HTTP/1.1\r\nHost: 127.0.0.1:" + puerto + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: MDEyMzQ1Njc4OWFiY2RlZg==\r\nSec-WebSocket-Version: 13\r\n\r\n");
		while( junto.find("\r\n\r\n") == std::string::npos )
		{
			char b[4096];
			ssize_t n = recv(cae, b, sizeof(b), 0);
			if( n <= 0 )
				return false;
			junto.append(b, n);
		}
		bool bien = junto.compare(0, 12, "HTTP/1.1 101") == 0;
		junto.erase(0, junto.find("\r\n\r\n") + 4);
		decir("{\"t\":\"hola\",\"version\":\"prueba\"}");
		return bien;
	}

	static std::string campo(const std::string &s, const std::string &cual, size_t desde = 0)
	{
		size_t a = s.find("\"" + cual + "\":", desde);
		if( a == std::string::npos )
			return "";
		a += cual.size() + 3;
		if( s[a] == '"' )
			return s.substr(a+1, s.find('"', a+1) - a - 1);
		return s.substr(a, s.find_first_of(",}", a) - a);
	}

	// Espera un mensaje de texto que cumpla
	bool espera(std::function<bool(const std::string &)> vale, std::string &s, double segundos = 40)
	{
		for( double hasta = reloj() + segundos*1e6; reloj() < hasta; )
		{
			int que = oir(s);
			if( que < 0 )
				return false;
			if( que == 1 && campo(s, "t") == "no" )
			{
				fprintf(stderr, "el servidor dijo que no: %s\n", s.c_str());
				return false;
			}
			if( que == 1 && vale(s) )
				return true;
		}
		return false;
	}

	// como: crear, unirse, mirar o entrar (con la partida empezada). Devuelve qué número soy, o 0
	int entrar(const std::string &como, const std::string &clave)
	{
		std::string s;
		la_clave = clave;
		entra = como == "entrar";
		if( !enchufar() )
			return 0;
		if( como == "crear" )
			decir("{\"t\":\"crear\",\"nombre\":\"" + nombre + "\",\"clave\":\"" + clave + "\"" + (abierta ? ",\"entran\":true}" : "}"));
		else
		{
			size_t donde = 0;		// la de ese nombre: en la lista puede haber otras
			if( !espera([&](const std::string &l) {
				size_t n = l.find("\"nombre\":\"" + nombre + "\"");
				if( campo(l, "t") != "lista" || n == std::string::npos )
					return false;
				donde = l.rfind("{", n);
				return (como != "mirar" && !entra) || campo(l, "empezo", donde) == "true";
			}, s) )
				return 0;
			sala = campo(s, "id", donde);
			decir("{\"t\":\"" + (entra ? "unirse" : como) + "\",\"sala\":\"" + sala + "\",\"clave\":\"" + clave + "\"}");
		}
		if( !espera([&](const std::string &l) { return campo(l, "t") == (como == "mirar" ? "mirando" : entra ? "entrando" : "dentro"); }, s) )
			return 0;
		sala = campo(s, "sala"), ficha = campo(s, "ficha");
		yo = como == "mirar" || entra ? 255 : atoi(campo(s, "yo").c_str());
		return yo;
	}

	void andar()
	{
		hilo = std::thread([this] {
			int pedida = -1;
			double vivo = reloj();
			std::string s;
			for( ;; )
			{
				bool ultima = termina;
				int32_t largo = 0;
				const uint8_t *sale = sim->red_sale(&largo);
				if( largo && !mandados_del_juego++ && abre_un_puerto() )
				{
					fprintf(stderr, "por Internet, el juego no tiene que dejar abierto ningún puerto de la red local\n");
					_exit(5);
				}
				if( largo && lleva_restos((const char *) sale, largo) )
				{
					fprintf(stderr, "una línea de la charla lleva restos de la memoria de esta PC\n");
					_exit(4);
				}
				if( largo )
					mandar(2, std::string((const char *) sale, largo));
				if( ultima )
					break;
				int n = sim->red_tanda();
				if( n >= 0 && n != pedida )
					decir("{\"t\":\"tanda\",\"n\":" + std::to_string(pedida = n) + "}");
				if( int quedan = avisar_lugares.exchange(-1); quedan >= 0 )
					decir("{\"t\":\"lugares\",\"n\":" + std::to_string(quedan) + "}");
				if( reloj() - vivo > 10e6 )
					vivo = reloj(), decir("{\"t\":\"vivo\"}");
				int que = oir(s);
				if( que == 1 && entra && yo == 255 && campo(s, "t") == "no" )
					sim->red_enlace(0);
				if( que == 1 && entra && campo(s, "t") == "dentro" )
					yo = atoi(campo(s, "yo").c_str()), ficha = campo(s, "ficha");
				if( que == 2 && graba )
				{
					uint32_t mide = s.size();
					fwrite(&mide, 4, 1, graba), fwrite(s.data(), 1, mide, graba), fflush(graba);
				}
				if( que == 2 )
					en_camino.push_back({ reloj() + demora*1000.0, s });
				for( ; !en_camino.empty() && en_camino.front().first <= reloj(); en_camino.pop_front() )
					sim->red_entra((const uint8_t *) en_camino.front().second.data(), en_camino.front().second.size());
				if( que < 0 || cortar )		// sin despedirse, como cuando se va el wifi
				{
					cortar = false, cortes++;
					close(cae);
					en_camino.clear();
					bool hay = false;		// insiste, como el juego: puede que el servidor esté volviendo a arrancar
					for( double hasta = reloj() + 28e6; !hay && reloj() < hasta && !termina; )
					{
						usleep(700000);
						if( !(hay = enchufar()) )
							close(cae);
					}
					if( !hay )
						return sim->red_enlace(0);
					pedida = -1;
					bool repasa = entra && sim->red_tanda() >= 0;		// todavía no tiene su lugar, o no le llegó lo último: otra vez desde donde iba
					if( repasa )
						yo = 255, decir("{\"t\":\"unirse\",\"sala\":\"" + sala + "\",\"clave\":\"" + la_clave + "\"}");
					else if( yo == 255 )
						decir("{\"t\":\"mirar\",\"sala\":\"" + sala + "\"}");
					else
						decir("{\"t\":\"vuelvo\",\"sala\":\"" + sala + "\",\"yo\":" + std::to_string(yo) + ",\"ficha\":\"" + ficha + "\"}");
					if( !espera([](const std::string &l) { return campo(l, "t") == "volviste" || campo(l, "t") == "entrando" || campo(l, "t") == "mirando"; }, s, 10) )
						return sim->red_enlace(0);
					sim->red_enlace(1);
				}
			}
			decir("{\"t\":\"salir\"}");
			mandar(8, "");
			shutdown(cae, SHUT_WR);
			for( char b[4096]; recv(cae, b, sizeof(b), 0) > 0; ) {}
			close(cae);
		});
	}

	void cerrar()
	{
		termina = true;
		if( hilo.joinable() )
			hilo.join();
	}
};
