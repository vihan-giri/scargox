#include <cstdio>
#include <string>
int main(){ std::string s="x"; for(int i=0;i<27;i++) s+=s; printf("%zu\n",s.size()); }
