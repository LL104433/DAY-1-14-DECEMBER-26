// Низкоуровневая версия: команда с клавиатуры -> голосовой ответ -> поиск в Яндекс Музыке
// MSVC: cl /EHsc /utf-8 jarvis.cpp     Тест: jarvis.exe --test
#include <cassert>
#include <iostream>
#include <string>
#ifdef _WIN32
#include <windows.h>
#include <shellapi.h>
#include <sapi.h>
#pragma comment(lib, "ole32.lib")
#pragma comment(lib, "sapi.lib")
#pragma comment(lib, "shell32.lib")
#endif

// Возвращает название после "поставь песню " или пустую строку
std::string parse(const std::string& s) {
    const std::string key = "поставь песню ";
    auto pos = s.find(key);
    return pos == std::string::npos ? "" : s.substr(pos + key.size());
}

// Кодирование UTF-8 для ссылки
std::string urlEncode(const std::string& s) {
    const char* hex = "0123456789ABCDEF";
    std::string out;
    for (unsigned char c : s) {
        if (isalnum(c) && c < 128) out += static_cast<char>(c);
        else { out += '%'; out += hex[c >> 4]; out += hex[c & 15]; }
    }
    return out;
}

void test() {
    assert(parse("поставь песню madk1d") == "madk1d");
    assert(parse("привет").empty());
    assert(urlEncode("a b") == "a%20b");
    std::cout << "OK\n";
}

int main(int argc, char** argv) {
    if (argc > 1 && std::string(argv[1]) == "--test") { test(); return 0; }
#ifdef _WIN32
    CoInitialize(nullptr);
    ISpVoice* voice = nullptr;
    CoCreateInstance(CLSID_SpVoice, nullptr, CLSCTX_ALL, IID_ISpVoice, (void**)&voice);
    wchar_t buf[512];
    DWORD n = 0;
    while (ReadConsoleW(GetStdHandle(STD_INPUT_HANDLE), buf, 512, &n, nullptr) && n) {
        char utf8[2048];
        int len = WideCharToMultiByte(CP_UTF8, 0, buf, n, utf8, sizeof(utf8), nullptr, nullptr);
        std::string line(utf8, len);
        while (!line.empty() && (line.back() == '\n' || line.back() == '\r')) line.pop_back();
        std::string song = parse(line);
        if (song.empty()) continue;
        if (voice) voice->Speak(L"Хорошо, открываю", SPF_DEFAULT, nullptr);
        std::string url = "https://music.yandex.ru/search?text=" + urlEncode(song);
        ShellExecuteA(nullptr, "open", url.c_str(), nullptr, nullptr, SW_SHOWNORMAL);
    }
    if (voice) voice->Release();
    CoUninitialize();
#endif
}
