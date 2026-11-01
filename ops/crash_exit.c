#include <signal.h>
#include <stdlib.h>
#include <unistd.h>
static char stk[65536];
static void h(int s){ _exit(128+s); }
__attribute__((constructor)) static void init(void){
  stack_t ss={.ss_sp=stk,.ss_size=sizeof stk,.ss_flags=0}; sigaltstack(&ss,0);
  struct sigaction sa={0}; sa.sa_handler=h; sa.sa_flags=SA_ONSTACK; sigemptyset(&sa.sa_mask);
  int sigs[]={SIGSEGV,SIGBUS,SIGABRT,SIGFPE,SIGILL};
  for(int i=0;i<5;i++) sigaction(sigs[i],&sa,0);
}
