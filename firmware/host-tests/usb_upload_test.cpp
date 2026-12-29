#include "../runtime/UsbUpload.h"
#include <cassert>
#include <string>
#include <cstdio>

int main(){
 using boxbert::runtime::UsbUploadLine;
 using E=UsbUploadLine::Event;
 UsbUploadLine parser;
 auto line=[&](const std::string& text,E result){
  for(char c:text)assert(parser.feed(c)==E::Consumed);
  assert(parser.feed('\n')==result);
 };
 for(char c:std::string("diag\n"))assert(parser.feed(c)==E::Legacy);
 const std::string payload=R"({"id":9,"op":"usbInfo","args":{}})";
 line("@BBU1 "+payload,E::Ready);
 assert(parser.json()==payload);
 line("@credentials",E::Invalid);
 line("@BBU1 ",E::Invalid);
 line("@BBU1 "+std::string(UsbUploadLine::MaxJson,'x'),E::Ready);
 line("@BBU1 "+std::string(UsbUploadLine::MaxJson+1,'x'),E::Invalid);
 line(std::string("@BBU1 ")+char(0)+payload,E::Invalid);
 line("@BBU1 "+payload,E::Ready);
 for(char c:std::string("radio-wifi\r\n"))assert(parser.feed(c)==E::Legacy);
 using boxbert::runtime::usbUploadOperation;
 for(auto op:{"uploadBegin","uploadChunk","uploadCommit","uploadAbort"})assert(usbUploadOperation(op));
 for(auto op:{"upload","read","play","settings","assign","assignButton","renameTag","credentials"})assert(!usbUploadOperation(op));
 std::puts("USB frame routing, bounds, recovery and upload allowlist: PASS");
}
