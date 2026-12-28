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

//Filename    : LoadCheck.cpp
//Description : Try a saved game in another process before leaving the current one

#include <errno.h>
#include <stdlib.h>
#ifdef __linux__
#include <signal.h>
#include <spawn.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#endif

#include <LoadCheck.h>
#include <OERROR.h>
#include <OGFILE.h>
#include <OSYS.h>

#ifdef __linux__

enum { CHECK_FRAMES = 40, CHECK_SECONDS = 5, CHECK_MEGABYTES = 2048, WAIT_SECONDS = 8 };

extern char **environ;

static long clock_ms()
{
	struct timespec now;
	clock_gettime(CLOCK_MONOTONIC, &now);
	return now.tv_sec*1000 + now.tv_nsec/1000000;
}

int load_check(const char *filePath)
{
	struct stat fileStat;
	if( !stat(filePath, &fileStat) && !S_ISREG(fileStat.st_mode) )		// reading a pipe could wait forever
		return 0;

	char program[] = "/proc/self/exe", option[] = "-checkload";
	char *argArray[] = { program, option, const_cast<char *>(filePath), NULL };
	pid_t pid;
	int status;

	if( posix_spawn(&pid, program, NULL, NULL, argArray, environ) )
		return 1;

	// The limit of set_limits() doesn't count the time it is waiting for a disk that doesn't answer

	long endTime = clock_ms() + WAIT_SECONDS*1000;
	pid_t endedPid;
	while( (endedPid = waitpid(pid, &status, WNOHANG)) == 0 || (endedPid < 0 && errno == EINTR) )
	{
		if( clock_ms() > endTime )
		{
			kill(pid, SIGKILL);
			waitpid(pid, &status, 0);
			return 1;		// it could not be tried
		}
		usleep(1000);
	}
	if( endedPid < 0 )
		return 1;
	return !WIFEXITED(status) || WEXITSTATUS(status) != LOAD_CHECK_BAD;
}

static void end_bad(int)
{
	_exit(LOAD_CHECK_BAD);
}

static void end_bad_error(const char *)
{
	_exit(LOAD_CHECK_BAD);
}

// The processor time and not the clock: with the computer busy, a good file takes longer
static void set_limits()
{
	static char stackArray[65536];		// for when what has ended is the stack
	stack_t signalStack = {};
	signalStack.ss_sp = stackArray;
	signalStack.ss_size = sizeof(stackArray);
	sigaltstack(&signalStack, NULL);

	struct sigaction action = {};
	action.sa_handler = end_bad;
	action.sa_flags = SA_ONSTACK;
	static const int signalArray[] = { SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGABRT, SIGXCPU };
	for( int i = 0; i < int(sizeof(signalArray)/sizeof(signalArray[0])); i++ )
		sigaction(signalArray[i], &action, NULL);

	struct rlimit seconds = { CHECK_SECONDS, CHECK_SECONDS+1 }, bytes = { rlim_t(CHECK_MEGABYTES) << 20, rlim_t(CHECK_MEGABYTES) << 20 };
	setrlimit(RLIMIT_CPU, &seconds);
	setrlimit(RLIMIT_AS, &bytes);
}

void run_load_check(const char *filePath)
{
	set_limits();
	err.set_extra_handler(NULL);		// no ERROR.SAV
	err.set_report_handler(end_bad_error);

	if( game_file.load_game("", filePath) != 1 )
		_exit(LOAD_CHECK_BAD);

	sys.sys_flag = SYS_RUN;
	sys.begin_loop(1);
	for( int i = 0; i < CHECK_FRAMES && !sys.signal_exit_flag; i++ )
		sys.process();
	_exit(0);		// without Sys::deinit(), which writes the config and the hall of fame
}

#else

int load_check(const char *)
{
	return 1;
}

void run_load_check(const char *)
{
	exit(1);
}

#endif
