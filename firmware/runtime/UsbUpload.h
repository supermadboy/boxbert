#pragma once
#include <cstddef>
#include <cstring>

namespace boxbert::runtime {
// Physical USB only. Lines starting with '@' are reserved (even malformed
// ones); never feed their contents into the legacy command parsers.
class UsbUploadLine {
 public:
 static constexpr char Prefix[]="@BBU1 ";
 static constexpr std::size_t MaxJson=640;
 enum class Event { Legacy, Consumed, Ready, Invalid };
 Event feed(char c){
  if(atStart){atStart=false;reserved=c=='@';length=0;bad=false;}
  if(c=='\n'){
   atStart=true;
   if(!reserved)return Event::Legacy;
   if(bad||length<=PrefixSize||std::memcmp(buffer,Prefix,PrefixSize)!=0)return Event::Invalid;
   buffer[length]='\0';return Event::Ready;
  }
  if(!reserved)return Event::Legacy;
  if(c=='\0'||length>=sizeof(buffer)-1)bad=true;
  else if(!bad)buffer[length++]=c;
  return Event::Consumed;
 }
 const char* json()const{return buffer+PrefixSize;}
 private:
 static constexpr std::size_t PrefixSize=sizeof(Prefix)-1;
 char buffer[PrefixSize+MaxJson+1]{};
 std::size_t length=0;
 bool atStart=true,reserved=false,bad=false;
};
inline bool usbUploadOperation(const char* op){
 return !std::strcmp(op,"uploadBegin")||!std::strcmp(op,"uploadChunk")||
        !std::strcmp(op,"uploadCommit")||!std::strcmp(op,"uploadAbort");
}
}
