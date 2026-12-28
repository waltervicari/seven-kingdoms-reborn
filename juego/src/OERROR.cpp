/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 1997,1998 Enlight Software Ltd.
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
 *
 */

//Filename    : OERR.CPP
//Description : Object Error Handling

#include <new>
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>

#ifdef USE_WINDOWS
#include <windows.h> // OutputDebugString
#endif

#include <stdarg.h>
#include <ALL.h>

#include <dbglog.h>
#include "gettext.h"

DBGLOG_DEFAULT_CHANNEL(fatal);

//------------------------------------------------//
//
// There are several types of errors :
//
// 1. Internal Errors caused by bugs of the program
// 2. Runtime Errors caused by using up of resources (memory) or
//    unexpected environment errors. (disk error)
//
//------------------------------------------------//

static void new_func_handler();
static void quit_program();

//---------- define static variable ----------//

static char error_flag=0;		// prevent error message dead loop

//------- Begin of function Error::Error ------------//
//
// Set new() operator error handler, new_handler() is called when
// new cannot allocate sufficient memory required.
//
Error::Error()
{
	std::set_new_handler(new_func_handler);        // set_new_handler() is a C++ function

	extra_handler = NULL;
	report_handler = NULL;
}
//-------- End of function Error::Error --------------//


//------- Begin of function new_func_handler ------------//
//
static void new_func_handler()
{
	err.mem();
}
//-------- End of function new_func_handler --------------//


//------- Begin of function quit_program ------------//
//
// Quit after an error, leaving the objects of the game as they are. exit() would
// destroy them without Sys::deinit(), in an order in which the map is freed before
// the firms that are on it.
//
static void quit_program()
{
	fflush( NULL );		// _Exit() doesn't do it
	_Exit( -2 );
}
//-------- End of function quit_program --------------//


//------- BEGIN OF FUNCTION Error::internal -----------//
//
// sample error message :
//
// Exit : Insufficient Memory
// File : ODYNARR.CPP
// Line : 453
//
// Continue ?
//
// <char*> errMsg   - the error message
// <char*> fileName - the file name of the CPP function cause error
//                    usually is __FILE__
// <int>   lineNum  - the line number of program cause error
//                    usually is __LINE__
//
void Error::internal(char* errMsg,const char* fileName,int lineNum)
{
#if defined(_MSC_VER) && defined(_DEBUG)
	// Let the debugger have a first shot at the error when in debug build, before clean-up happens.
	__debugbreak();
#endif

 	if( error_flag )	// prevent error message dead loop
		return;

	error_flag=1;

	//-------------------------------------------------//

	char strBuf[200];

	if( extra_handler )		// all the extra error handler first
		(*extra_handler)();

	if( errMsg )
		snprintf(strBuf, sizeof(strBuf), _("Error : %s\nFile : %s\nLine : %d\n"), errMsg,fileName,lineNum );
	else
		snprintf(strBuf, sizeof(strBuf), _("Error on File : %s\nLine : %d\n"),fileName,lineNum );

	//-------- display error message -------//

	ERR("%s\n", strBuf);
#ifdef USE_WINDOWS
	OutputDebugString( strBuf );
#endif

	if( report_handler )
		(*report_handler)( strBuf );

	quit_program();
}
//--------- END OF FUNCTION Error::internal ----------//


//------- BEGIN OF FUNCTION Error::mem -----------//
//
// There is no memory left to save the screen, so don't use v_pop.ask(),
// direct output to screen.
//
void Error::mem()
{
#if defined(_MSC_VER) && defined(_DEBUG)
	// Let the debugger have a first shot at the error when in debug build, before clean-up happens.
	__debugbreak();
#endif

	if( error_flag )	// prevent error message dead loop
		return;

	error_flag=1;

	//-------------------------------------------------//

	if( extra_handler )
		(*extra_handler)();

	const char* strBuf = _("Insufficient Memory, execution interrupt.");

	//-------- display error message -------//

	ERR("%s\n", strBuf);
#ifdef USE_WINDOWS
	OutputDebugString( strBuf );
#endif

	if( report_handler )
		(*report_handler)( strBuf );

	quit_program();
}
//--------- END OF FUNCTION Error::mem ----------//


//------- BEGIN OF FUNCTION Error::msg -----------//
//
// <char*> formated erorr message with % argument
// <....>  the argument list
//
void Error::msg( const char *format, ... )
{
	if( error_flag )	// prevent error message dead loop
		return;

	error_flag=1;

	//-------------------------------------------------//

	//---- translate the message and the arguments into one message ----//

	char strBuf[100];

	va_list argPtr;        // the argument list structure

	va_start( argPtr, format );
	vsprintf( strBuf, format, argPtr );

	va_end( argPtr );

	//-------- display error message -------//

	ERR("%s\n", strBuf);
#ifdef USE_WINDOWS
	OutputDebugString( strBuf );
#endif

	if( report_handler )
		(*report_handler)( strBuf );

	error_flag = 0;		// this error does not exit program
}
//--------- END OF FUNCTION Error::msg ----------//


//------- BEGIN OF FUNCTION Error::run --------//
//
// <char*> formated error message with % argument
// <....>  the argument list
//
void Error::run( const char *format, ... )
{
#if defined(_MSC_VER) && defined(_DEBUG)
	// Let the debugger have a first shot at the error when in debug build, before clean-up happens.
	__debugbreak();
#endif

	if( error_flag )	// prevent error message dead loop
		return;

	error_flag=1;

	//-------------------------------------------------//

	if( extra_handler )
		(*extra_handler)();

	//---- translate the message and the arguments into one message ----//

	char strBuf[100];

	va_list argPtr;        // the argument list structure

	va_start( argPtr, format );
	vsprintf( strBuf, format, argPtr );

	va_end( argPtr );

	//-------- display error message -------//

	ERR("%s\n", strBuf);
#ifdef USE_WINDOWS
	OutputDebugString( strBuf );
#endif

	if( report_handler )
		(*report_handler)( strBuf );

	quit_program();
}
//---------- END OF FUNCTION Error::run -----------//

