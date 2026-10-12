/* Copyright 2002, Red Hat Inc. - all rights reserved */
/*
FUNCTION
<<getdelim>>---read a line up to a specified line delimiter

INDEX
	getdelim

SYNOPSIS
	#include <stdio.h>
	int getdelim(char **<[bufptr]>, size_t *<[n]>,
                     int <[delim]>, FILE *<[fp]>);

DESCRIPTION
<<getdelim>> reads a file <[fp]> up to and possibly including a specified
delimiter <[delim]>.  The line is read into a buffer pointed to
by <[bufptr]> and designated with size *<[n]>.  If the buffer is
not large enough, it will be dynamically grown by <<getdelim>>.
As the buffer is grown, the pointer to the size <[n]> will be
updated.

RETURNS
<<getdelim>> returns <<-1>> if no characters were successfully read;
otherwise, it returns the number of bytes successfully read.
At end of file, the result is nonzero.

PORTABILITY
<<getdelim>> is a glibc extension.

No supporting OS subroutines are directly required.
*/

#include <_ansi.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include "local.h"

#define MIN_LINE_SIZE 4
#define DEFAULT_LINE_SIZE 128

ssize_t
__getdelim (char **bufptr,
       size_t *n,
       int delim,
       FILE *fp)
{
  char *buf;
  char *replacement;
  size_t used = 0, newsize;
  /* newlib ssize_t is the signed counterpart of size_t. Reserve one byte
     beyond the largest representable result for the terminating NUL. */
  const size_t max_line_size = (size_t)-1 >> 1;
  ssize_t result = -1;
  int ch;

  if (fp == NULL)
    {
      errno = EINVAL;
      return -1;
    }

  CHECK_INIT (_REENT, fp);
  _newlib_flockfile_start (fp);

  if (bufptr == NULL || n == NULL)
    {
      errno = EINVAL;
      fp->_flags |= __SERR;
      goto done;
    }
  if (__sfeof (fp) || __sferror (fp))
    goto done;
  buf = *bufptr;
  if (buf == NULL || *n < MIN_LINE_SIZE)
    {
      replacement = (char *)realloc (buf, DEFAULT_LINE_SIZE);
      if (replacement == NULL)
        {
          errno = ENOMEM;
          fp->_flags |= __SERR;
          goto done;
        }
      buf = replacement;
      *bufptr = buf;
      *n = DEFAULT_LINE_SIZE;
    }
  buf[0] = '\0';

  while ((ch = getc_unlocked (fp)) != EOF)
    {
      if (used == max_line_size)
        {
          errno = EOVERFLOW;
          fp->_flags |= __SERR;
          goto done;
        }
      if (used + 1 >= *n)
        {
          newsize = *n > (max_line_size + 1) / 2
              ? max_line_size + 1 : *n * 2;
          if (newsize < used + 2)
            newsize = used + 2;
          replacement = (char *)realloc (buf, newsize);
          if (replacement == NULL)
            {
              errno = ENOMEM;
              fp->_flags |= __SERR;
              goto done;
            }
          buf = replacement;
          *bufptr = buf;
          *n = newsize;
        }
      buf[used++] = (char)ch;
      buf[used] = '\0';
      if (ch == delim)
        break;
    }
  if (used != 0 && !__sferror (fp))
    result = (ssize_t)used;
done:
  _newlib_flockfile_end (fp);
  return result;
}

