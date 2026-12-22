#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void){
    size_t cap=2,len=1; char*s=malloc(cap); s[0]='x'; s[1]=0;
    for(int i=0;i<27;i++){ if(len*2+1>cap){cap=len*2+1;s=realloc(s,cap);} memcpy(s+len,s,len); len*=2; s[len]=0; }
    printf("%zu\n",len);
}
