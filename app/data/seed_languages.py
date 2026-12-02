"""Dasturlash tillari bo'yicha boshlang'ich ma'lumotlar.

Bu fayl faqat birinchi ishga tushirishda bazaga yoziladi. Keyin barcha
o'zgarishlarni bot ichidagi admin paneldan qilasiz.
"""
from __future__ import annotations

LANGUAGES: list[dict] = [
    # ------------------------------------------------------------------ PYTHON
    {
        "slug": "python", "name": "Python", "emoji": "🐍",
        "about": (
            "Python — 1991-yilda Guido van Rossum yaratgan, o'qilishi oson va sodda sintaksisli til. "
            "Yangi boshlovchilar uchun eng mashhur tanlov va dunyodagi eng ko'p ishlatiladigan tillardan biri.\n\n"
            "**Xususiyatlari:** dinamik tiplash, interpretator orqali ishlaydi, juda katta kutubxonalar ekotizimi (PyPI)."
        ),
        "capabilities": [
            "Web backend: Django, FastAPI, Flask",
            "Sun'iy intellekt va Machine Learning: PyTorch, scikit-learn",
            "Ma'lumotlar tahlili: pandas, NumPy, Matplotlib",
            "Telegram botlar: aiogram, python-telegram-bot",
            "Avtomatlashtirish, skriptlar, web scraping",
            "Kiberxavfsizlik vositalari va DevOps skriptlari",
        ],
        "example": ("python", '''
# Ro'yxatdagi juft sonlarning kvadratlari
sonlar = [1, 2, 3, 4, 5, 6]
kvadratlar = [n ** 2 for n in sonlar if n % 2 == 0]
print(kvadratlar)  # [4, 16, 36]

# Funksiya va f-string
def salom(ism: str) -> str:
    return f"Salom, {ism}!"

print(salom("Ali"))
''', "List comprehension va f-string — Python'ning eng qulay imkoniyatlari."),
        "roadmap": [
            "Sintaksis: o'zgaruvchilar, tiplar, shartlar, sikllar",
            "Funksiyalar, list/dict/set, fayllar bilan ishlash",
            "OOP: klasslar, meros, dunder metodlar",
            "Modullar, pip, virtual muhit (venv)",
            "Yo'nalish tanlash: Web (Django/FastAPI), Data Science yoki botlar",
            "Git, SQL, testlar (pytest) va real loyiha",
        ],
        "resources": [
            ("Rasmiy hujjatlar", "https://docs.python.org/3/"),
            ("Python tutorial (rasmiy)", "https://docs.python.org/3/tutorial/"),
            ("Real Python", "https://realpython.com/"),
            ("Backend yo'l xaritasi", "https://roadmap.sh/python"),
        ],
        "tips": [
            "Ro'yxat yaratishda `for` sikl o'rniga list comprehension ishlating: `[x * 2 for x in data]` — qisqa va tezroq.",
            "Har bir loyiha uchun alohida virtual muhit yarating: `python -m venv venv`. Kutubxonalar bir-biriga aralashmaydi.",
            "Lug'atdan qiymat olishda `d[key]` o'rniga `d.get(key, default)` ishlating — KeyError xatosidan qutulasiz.",
            "Faylni har doim `with open(...) as f:` orqali oching — fayl avtomatik yopiladi.",
            "Ikki o'zgaruvchini almashtirish uchun vaqtinchalik o'zgaruvchi kerak emas: `a, b = b, a`.",
            "`enumerate()` indeks va qiymatni birga beradi: `for i, item in enumerate(items):`.",
        ],
        "quiz": [
            ("`len([1, [2, 3], 4])` nimaga teng?", ["3", "4", "2", "Xato beradi"], 0,
             "Ichki ro'yxat bitta element hisoblanadi: 1, [2, 3], 4."),
            ("Python'da o'zgarmas (immutable) tip qaysi?", ["list", "dict", "tuple", "set"], 2,
             "tuple yaratilgandan keyin o'zgartirib bo'lmaydi."),
            ("`print(3 // 2)` natijasi?", ["1.5", "1", "2", "1.0"], 1,
             "// — butun bo'lish operatori, kasr qismini tashlab yuboradi."),
            ("Virtual muhit yaratish buyrug'i qaysi?", ["pip venv", "python -m venv venv", "python install venv", "venv new"], 1,
             "python -m venv <nom> yangi virtual muhit yaratadi."),
        ],
    },
    # -------------------------------------------------------------- JAVASCRIPT
    {
        "slug": "javascript", "name": "JavaScript", "emoji": "🟨",
        "about": (
            "JavaScript — brauzerda ishlaydigan yagona dasturlash tili. Har bir zamonaviy sayt undan foydalanadi. "
            "Node.js tufayli server tomonda ham ishlaydi.\n\n"
            "**Xususiyatlari:** dinamik tiplash, asinxron dasturlash (Promise, async/await), eng katta paketlar ombori (npm)."
        ),
        "capabilities": [
            "Frontend: React, Vue, Angular, Svelte",
            "Backend: Node.js, Express, NestJS",
            "Mobil ilovalar: React Native",
            "Desktop ilovalar: Electron (VS Code shu asosda)",
            "Telegram Mini App va botlar",
            "Brauzer o'yinlari va interaktiv saytlar",
        ],
        "example": ("javascript", '''
// Massiv metodlari
const narxlar = [120, 45, 300, 80];
const qimmat = narxlar.filter(n => n > 100);
const jami = narxlar.reduce((sum, n) => sum + n, 0);
console.log(qimmat, jami); // [120, 300] 545

// Asinxron so'rov
async function userOl(id) {
  const res = await fetch(`https://api.example.com/users/${id}`);
  return res.json();
}
''', "filter/reduce va async/await — zamonaviy JS ning asosi."),
        "roadmap": [
            "HTML va CSS asoslari",
            "JS sintaksisi: let/const, funksiyalar, massivlar, obyektlar",
            "DOM bilan ishlash va hodisalar (events)",
            "Asinxronlik: callback, Promise, async/await, fetch",
            "Framework: React (eng ko'p vakansiya) yoki Vue",
            "Node.js, Git, TypeScript va portfolio loyihalar",
        ],
        "resources": [
            ("MDN Web Docs", "https://developer.mozilla.org/en-US/docs/Web/JavaScript"),
            ("javascript.info", "https://javascript.info/"),
            ("Frontend yo'l xaritasi", "https://roadmap.sh/frontend"),
            ("React rasmiy hujjatlari", "https://react.dev/learn"),
        ],
        "tips": [
            "`var` ishlatmang. O'zgarmaydigan qiymat uchun `const`, o'zgaradigani uchun `let`.",
            "Har doim `===` ishlating, `==` emas. `0 == ''` natijasi true, bu esa kutilmagan xatolarga olib keladi.",
            "Chuqur obyekt xususiyatini xavfsiz o'qish: `user?.address?.city` — xato bermaydi, undefined qaytaradi.",
            "Standart qiymat uchun `??` ishlating: `count ?? 0` faqat null/undefined da ishlaydi, `||` esa 0 ni ham almashtiradi.",
            "Bir nechta mustaqil so'rovni parallel bajaring: `await Promise.all([a(), b()])`.",
        ],
        "quiz": [
            ("`typeof null` natijasi nima?", ["\"null\"", "\"object\"", "\"undefined\"", "\"number\""], 1,
             "Bu JS ning tarixiy xatosi: typeof null === 'object'."),
            ("Qaysi kalit so'z qayta tayinlab bo'lmaydigan o'zgaruvchi yaratadi?", ["var", "let", "const", "static"], 2,
             "const bilan e'lon qilingan o'zgaruvchiga qayta qiymat berib bo'lmaydi."),
            ("`[1, 2, 3].map(x => x * 2)` natijasi?", ["[1, 2, 3]", "[2, 4, 6]", "6", "12"], 1,
             "map har bir elementga funksiyani qo'llab, yangi massiv qaytaradi."),
            ("`0.1 + 0.2 === 0.3` natijasi?", ["true", "false", "NaN", "Xato"], 1,
             "Suzuvchi nuqtali sonlar aniqligi tufayli natija 0.30000000000000004."),
        ],
    },
    # -------------------------------------------------------------- TYPESCRIPT
    {
        "slug": "typescript", "name": "TypeScript", "emoji": "🔷",
        "about": (
            "TypeScript — Microsoft yaratgan, JavaScript ustiga statik tiplar qo'shilgan til. "
            "Kod JavaScript ga kompilyatsiya qilinadi va hamma joyda ishlaydi.\n\n"
            "**Nega kerak:** xatolar kod ishga tushmasdan oldin topiladi, katta loyihalarni boshqarish osonlashadi."
        ),
        "capabilities": [
            "Katta frontend loyihalar: React, Angular (TS da yozilgan), Vue",
            "Backend: NestJS, Express, Deno, Bun",
            "Kutubxona va SDK yaratish",
            "Full-stack: Next.js",
        ],
        "example": ("typescript", '''
interface User {
  id: number;
  name: string;
  email?: string; // ixtiyoriy maydon
}

function greet(user: User): string {
  return `Salom, ${user.name}`;
}

greet({ id: 1, name: "Ali" });   // ✅
// greet({ id: "1" });           // ❌ kompilyatsiyada xato
''', "Interfeys tufayli noto'g'ri ma'lumot kod ishga tushmasdan oldin aniqlanadi."),
        "roadmap": [
            "Avval JavaScript ni yaxshi o'rganing",
            "Asosiy tiplar, interface va type",
            "Union, generic, utility types (Partial, Pick, Omit)",
            "tsconfig.json va strict rejim",
            "React + TS yoki NestJS bilan loyiha",
        ],
        "resources": [
            ("Rasmiy qo'llanma", "https://www.typescriptlang.org/docs/handbook/intro.html"),
            ("TS Playground", "https://www.typescriptlang.org/play"),
            ("TypeScript yo'l xaritasi", "https://roadmap.sh/typescript"),
        ],
        "tips": [
            "tsconfig.json da `\"strict\": true` ni yoqing — TS ning asosiy foydasi shunda.",
            "`any` dan qoching. Tip noma'lum bo'lsa `unknown` ishlating va tekshirib keyin foydalaning.",
            "Mavjud tipdan yangisini yasang: `Partial<User>`, `Pick<User, 'id' | 'name'>`.",
            "Obyekt kalitlarini cheklash uchun `as const` va `keyof typeof` juda qulay.",
        ],
        "quiz": [
            ("Tip noma'lum bo'lsa, `any` o'rniga nima ishlatish xavfsizroq?", ["never", "unknown", "void", "object"], 1,
             "unknown ishlatishdan oldin tipni tekshirishni talab qiladi."),
            ("`Partial<T>` nima qiladi?", ["Barcha maydonlarni majburiy qiladi", "Barcha maydonlarni ixtiyoriy qiladi",
                                            "Maydonlarni o'chiradi", "Faqat o'qish uchun qiladi"], 1,
             "Partial<T> barcha xususiyatlarga ? qo'shadi."),
            ("TypeScript kodi brauzerda qanday ishlaydi?", ["To'g'ridan-to'g'ri", "JavaScript ga kompilyatsiya qilinadi",
                                                            "WebAssembly orqali", "Plagin orqali"], 1,
             "tsc kompilyatori TS ni oddiy JS ga aylantiradi."),
        ],
    },
    # -------------------------------------------------------------------- JAVA
    {
        "slug": "java", "name": "Java", "emoji": "☕",
        "about": (
            "Java — 1995-yilda chiqqan, \"bir marta yoz, hamma joyda ishlat\" tamoyiliga asoslangan til. "
            "Kod JVM (Java Virtual Machine) da ishlaydi.\n\n"
            "**Xususiyatlari:** qat'iy tiplash, to'liq OOP, ishonchlilik. Banklar va yirik kompaniyalarda keng qo'llaniladi."
        ),
        "capabilities": [
            "Korporativ backend: Spring Boot",
            "Bank va to'lov tizimlari",
            "Android ilovalar (hozir ko'proq Kotlin)",
            "Katta ma'lumotlar: Hadoop, Kafka",
            "O'yinlar (Minecraft Java'da yozilgan)",
        ],
        "example": ("java", '''
import java.util.List;

public class Main {
    record Mahsulot(String nom, int narx) {}

    public static void main(String[] args) {
        List<Mahsulot> list = List.of(
            new Mahsulot("Non", 4000),
            new Mahsulot("Sut", 12000)
        );
        int jami = list.stream().mapToInt(Mahsulot::narx).sum();
        System.out.println("Jami: " + jami);
    }
}
''', "record va Stream API — zamonaviy Java uslubi."),
        "roadmap": [
            "Sintaksis, tiplar, shartlar, sikllar",
            "OOP: klass, interfeys, meros, polimorfizm",
            "Collections (List, Map, Set) va Stream API",
            "Exception, fayllar, multithreading asoslari",
            "Maven/Gradle, SQL, JDBC",
            "Spring Boot bilan REST API va loyiha",
        ],
        "resources": [
            ("dev.java — rasmiy o'quv", "https://dev.java/learn/"),
            ("Spring Boot hujjatlari", "https://spring.io/projects/spring-boot"),
            ("Java yo'l xaritasi", "https://roadmap.sh/java"),
        ],
        "tips": [
            "Satrlarni `==` bilan emas, `.equals()` bilan solishtiring.",
            "Sikl ichida satr qo'shish uchun `StringBuilder` ishlating — `+` har safar yangi obyekt yaratadi.",
            "null tekshiruvlarini kamaytirish uchun `Optional` dan foydalaning.",
            "Faqat ma'lumot saqlovchi klasslar uchun `record` ishlating (Java 16+).",
        ],
        "quiz": [
            ("Java'da satrlarni to'g'ri solishtirish usuli?", ["a == b", "a.equals(b)", "a === b", "compare(a, b)"], 1,
             "== havolani solishtiradi, .equals() esa qiymatni."),
            ("Java kodi qayerda ishlaydi?", ["CLR", "JVM", "V8", "LLVM"], 1,
             "Java bytecode JVM da bajariladi."),
            ("Takrorlanmaydigan elementlar to'plami qaysi?", ["List", "Set", "Queue", "Array"], 1,
             "Set dublikatlarni saqlamaydi."),
        ],
    },
    # ---------------------------------------------------------------------- C#
    {
        "slug": "csharp", "name": "C#", "emoji": "🟣",
        "about": (
            "C# — Microsoft yaratgan zamonaviy, ko'p maqsadli til. .NET platformasida ishlaydi va Windows, Linux, macOS da yuradi.\n\n"
            "**Xususiyatlari:** qat'iy tiplash, LINQ, async/await, kuchli IDE (Visual Studio, Rider)."
        ),
        "capabilities": [
            "Web backend: ASP.NET Core",
            "O'yinlar: Unity (eng mashhur o'yin dvigateli)",
            "Desktop: WPF, WinForms, MAUI",
            "Mobil: .NET MAUI",
            "Korporativ va bank tizimlari",
        ],
        "example": ("csharp", '''
var talabalar = new List<(string Ism, int Ball)>
{
    ("Ali", 85), ("Vali", 92), ("Sami", 70)
};

var alochilar = talabalar
    .Where(t => t.Ball >= 80)
    .OrderByDescending(t => t.Ball)
    .Select(t => t.Ism);

Console.WriteLine(string.Join(", ", alochilar)); // Vali, Ali
''', "LINQ — ma'lumotlarni SQL ga o'xshash tarzda filtrlash."),
        "roadmap": [
            "Sintaksis va asosiy tiplar",
            "OOP, interfeyslar, generic",
            "LINQ, kolleksiyalar, async/await",
            "Yo'nalish: ASP.NET Core (web) yoki Unity (o'yin)",
            "Entity Framework va SQL",
        ],
        "resources": [
            ("Microsoft Learn — C#", "https://learn.microsoft.com/en-us/dotnet/csharp/"),
            ("ASP.NET Core", "https://learn.microsoft.com/en-us/aspnet/core/"),
            ("Unity Learn", "https://learn.unity.com/"),
        ],
        "tips": [
            "Resurslarni avtomatik yopish uchun `using var` ishlating.",
            "Satrlarni yig'ishda interpolatsiya qulay: `$\"Salom, {ism}\"`.",
            "Nullable reference types ni yoqing — null xatolarini kompilyator ogohlantiradi.",
            "`async void` dan qoching (event handlerlardan tashqari) — `async Task` qaytaring.",
        ],
        "quiz": [
            ("Unity o'yin dvigateli asosan qaysi tilni ishlatadi?", ["C++", "C#", "Java", "Lua"], 1,
             "Unity skriptlari C# da yoziladi."),
            ("LINQ da filtrlash metodi qaysi?", ["Select", "Where", "Filter", "Find"], 1,
             "Where shart bo'yicha filtrlaydi, Select esa o'zgartiradi."),
            ("C# qaysi platformada ishlaydi?", ["JVM", ".NET", "Node.js", "Python VM"], 1,
             "C# .NET runtime (CLR) da bajariladi."),
        ],
    },
    # --------------------------------------------------------------------- C++
    {
        "slug": "cpp", "name": "C++", "emoji": "⚙️",
        "about": (
            "C++ — yuqori tezlik va xotirani to'liq boshqarish imkonini beruvchi til. C tilining kengaytmasi sifatida yaratilgan.\n\n"
            "**Xususiyatlari:** kompilyatsiya qilinadi, juda tez ishlaydi, OOP va shablonlar (templates). O'rganish qiyinroq."
        ),
        "capabilities": [
            "O'yin dvigatellari: Unreal Engine",
            "Operatsion tizimlar va drayverlar",
            "Brauzerlar (Chrome), ma'lumotlar bazalari",
            "Olimpiada dasturlash (competitive programming)",
            "Embedded tizimlar, robototexnika",
            "Yuqori chastotali savdo tizimlari",
        ],
        "example": ("cpp", '''
#include <iostream>
#include <vector>
#include <algorithm>

int main() {
    std::vector<int> a = {5, 2, 9, 1};
    std::sort(a.begin(), a.end());
    for (int x : a) std::cout << x << " ";  // 1 2 5 9
    return 0;
}
''', "STL (vector, sort) — C++ ning eng ko'p ishlatiladigan qismi."),
        "roadmap": [
            "Sintaksis, tiplar, sikllar, funksiyalar",
            "Massivlar, ko'rsatkichlar (pointer) va havolalar",
            "OOP: klasslar, konstruktor/destruktor",
            "STL: vector, map, set, algoritmlar",
            "Smart pointer, RAII, move semantics",
            "Algoritmlar va ma'lumotlar tuzilmalari (olimpiada uchun)",
        ],
        "resources": [
            ("LearnCpp.com", "https://www.learncpp.com/"),
            ("cppreference", "https://en.cppreference.com/"),
            ("Codeforces (masalalar)", "https://codeforces.com/"),
            ("C++ yo'l xaritasi", "https://roadmap.sh/cpp"),
        ],
        "tips": [
            "Xom `new/delete` o'rniga `std::unique_ptr` va `std::make_unique` ishlating — xotira sizib chiqmaydi.",
            "Katta obyektlarni funksiyaga `const T&` bilan uzating, nusxa olinmaydi.",
            "Olimpiadada kiritishni tezlashtirish: `ios::sync_with_stdio(false); cin.tie(nullptr);`.",
            "C uslubidagi massiv o'rniga `std::vector` yoki `std::array` ishlating.",
        ],
        "quiz": [
            ("Dinamik massiv uchun STL konteyneri qaysi?", ["std::list", "std::vector", "std::map", "std::set"], 1,
             "vector — o'lchami o'zgaradigan massiv."),
            ("Xotirani avtomatik boshqaradigan ko'rsatkich?", ["int*", "void*", "std::unique_ptr", "auto*"], 2,
             "unique_ptr obyekt doirasidan chiqqanda xotirani o'zi bo'shatadi."),
            ("Unreal Engine qaysi tilda yozilgan?", ["C#", "C++", "Rust", "Java"], 1,
             "Unreal Engine C++ asosida qurilgan."),
        ],
    },
    # ---------------------------------------------------------------------- GO
    {
        "slug": "go", "name": "Go", "emoji": "🐹",
        "about": (
            "Go (Golang) — Google yaratgan, sodda va juda tez til. Serverlar va bulut xizmatlari uchun mo'ljallangan.\n\n"
            "**Xususiyatlari:** kompilyatsiya qilinadi, goroutine orqali oson parallellik, sodda sintaksis."
        ),
        "capabilities": [
            "Yuqori yuklamali backend va mikroservislar",
            "DevOps vositalari: Docker va Kubernetes Go'da yozilgan",
            "CLI dasturlar",
            "Tarmoq xizmatlari, API gateway",
        ],
        "example": ("go", '''
package main

import (
    "fmt"
    "sync"
)

func main() {
    var wg sync.WaitGroup
    for i := 1; i <= 3; i++ {
        wg.Add(1)
        go func(n int) {
            defer wg.Done()
            fmt.Println("Ishchi", n, "tayyor")
        }(i)
    }
    wg.Wait()
}
''', "go kalit so'zi funksiyani alohida goroutine da parallel ishga tushiradi."),
        "roadmap": [
            "Sintaksis, slice, map, struct",
            "Interfeyslar va xatolarni qayta ishlash",
            "Goroutine va channel",
            "net/http bilan REST API",
            "Gin/Fiber/Echo framework, PostgreSQL, Docker",
        ],
        "resources": [
            ("A Tour of Go", "https://go.dev/tour/"),
            ("Go by Example", "https://gobyexample.com/"),
            ("Go yo'l xaritasi", "https://roadmap.sh/golang"),
        ],
        "tips": [
            "Xatolarni e'tiborsiz qoldirmang: `if err != nil { return err }` — Go uslubi shunday.",
            "Kodni har doim `gofmt` (yoki `go fmt`) bilan formatlang.",
            "Xatoga kontekst qo'shing: `fmt.Errorf(\"user olish: %w\", err)`.",
            "Kanal o'qishda `select` bilan timeout qo'ying, aks holda goroutine osilib qolishi mumkin.",
        ],
        "quiz": [
            ("Go'da parallel funksiya qanday ishga tushiriladi?", ["async f()", "go f()", "thread f()", "spawn f()"], 1,
             "go kalit so'zi yangi goroutine yaratadi."),
            ("Docker qaysi tilda yozilgan?", ["Python", "Go", "Rust", "C"], 1,
             "Docker va Kubernetes Go'da yozilgan."),
            ("Go'da xatolar odatda qanday qaytariladi?", ["Exception", "Qiymat sifatida (error)", "Panic", "Global o'zgaruvchi"], 1,
             "Funksiya oxirgi qiymat sifatida error qaytaradi."),
        ],
    },
    # --------------------------------------------------------------------- PHP
    {
        "slug": "php", "name": "PHP", "emoji": "🐘",
        "about": (
            "PHP — web uchun yaratilgan server tili. Internetdagi saytlarning katta qismi (jumladan WordPress) PHP da ishlaydi.\n\n"
            "**Xususiyatlari:** o'rganish oson, hosting arzon, PHP 8 dan beri ancha tez va zamonaviy."
        ),
        "capabilities": [
            "Web saytlar va backend: Laravel, Symfony",
            "CMS: WordPress, Joomla",
            "Internet do'konlar: WooCommerce, Magento",
            "REST API va Telegram botlar",
        ],
        "example": ("php", '''
<?php
declare(strict_types=1);

function chegirma(float $narx, int $foiz): float {
    return $narx * (100 - $foiz) / 100;
}

$mahsulotlar = ['Telefon' => 3_000_000, 'Quloqchin' => 250_000];
foreach ($mahsulotlar as $nom => $narx) {
    echo "$nom: " . chegirma($narx, 10) . " so'm\\n";
}
''', "strict_types va tip ko'rsatish — zamonaviy PHP uslubi."),
        "roadmap": [
            "HTML/CSS asoslari",
            "PHP sintaksisi, massivlar, funksiyalar",
            "Formalar, sessiya, cookie",
            "OOP va Composer",
            "MySQL/PostgreSQL va PDO",
            "Laravel framework bilan loyiha",
        ],
        "resources": [
            ("Rasmiy qo'llanma", "https://www.php.net/manual/en/"),
            ("Laravel hujjatlari", "https://laravel.com/docs"),
            ("PHP The Right Way", "https://phptherightway.com/"),
        ],
        "tips": [
            "SQL so'rovlarda har doim prepared statement (PDO) ishlating — SQL injection dan himoya.",
            "Parollarni `password_hash()` bilan saqlang va `password_verify()` bilan tekshiring.",
            "Fayl boshiga `declare(strict_types=1);` yozing — tip xatolari aniq ko'rinadi.",
            "Foydalanuvchi ma'lumotini chiqarishda `htmlspecialchars()` ishlating — XSS dan himoya.",
        ],
        "quiz": [
            ("PHP'da o'zgaruvchi qaysi belgi bilan boshlanadi?", ["@", "$", "#", "&"], 1,
             "Barcha o'zgaruvchilar $ bilan boshlanadi: $ism."),
            ("Eng mashhur PHP framework qaysi?", ["Django", "Laravel", "Rails", "Spring"], 1,
             "Laravel — PHP dagi eng ommabop framework."),
            ("Parolni xavfsiz saqlash funksiyasi?", ["md5()", "sha1()", "password_hash()", "base64_encode()"], 2,
             "password_hash() zamonaviy va tuzli (salt) xeshlash qiladi."),
        ],
    },
    # ------------------------------------------------------------------ KOTLIN
    {
        "slug": "kotlin", "name": "Kotlin", "emoji": "🟪",
        "about": (
            "Kotlin — JetBrains yaratgan zamonaviy til. Google uni Android uchun asosiy til deb e'lon qilgan.\n\n"
            "**Xususiyatlari:** Java bilan to'liq mos, qisqa sintaksis, null xavfsizligi, coroutines."
        ),
        "capabilities": [
            "Android ilovalar (Jetpack Compose)",
            "Backend: Ktor, Spring Boot",
            "Kotlin Multiplatform: Android + iOS uchun umumiy kod",
        ],
        "example": ("kotlin", '''
data class User(val name: String, val age: Int)

fun main() {
    val users = listOf(User("Ali", 20), User("Vali", 17))
    val kattalar = users.filter { it.age >= 18 }.map { it.name }
    println(kattalar) // [Ali]

    val email: String? = null
    println(email?.length ?: 0) // null xavfsiz
}
''', "data class, lambda va null-xavfsiz operatorlar."),
        "roadmap": [
            "Kotlin sintaksisi va null safety",
            "Kolleksiyalar va lambda",
            "OOP, data/sealed class",
            "Coroutines",
            "Android: Jetpack Compose, ViewModel, Room",
        ],
        "resources": [
            ("Kotlin hujjatlari", "https://kotlinlang.org/docs/home.html"),
            ("Android Developers", "https://developer.android.com/courses"),
            ("Android yo'l xaritasi", "https://roadmap.sh/android"),
        ],
        "tips": [
            "`!!` operatoridan qoching — u NullPointerException beradi. `?.` va `?:` ishlating.",
            "O'zgarmaydigan qiymatlar uchun `val`, faqat zarur bo'lsa `var`.",
            "Holatlarni ifodalash uchun `sealed class` va `when` juda qulay.",
            "Yangi Android loyihalarni XML o'rniga Jetpack Compose da boshlang.",
        ],
        "quiz": [
            ("Kotlin'da o'zgarmas o'zgaruvchi qanday e'lon qilinadi?", ["var", "val", "const var", "let"], 1,
             "val — faqat bir marta qiymat beriladi."),
            ("`a ?: b` operatori nima qiladi?", ["a null bo'lsa b ni qaytaradi", "a va b ni qo'shadi",
                                                  "Xato tashlaydi", "a ni b ga tenglaydi"], 0,
             "Elvis operatori: chap tomon null bo'lsa o'ng tomon olinadi."),
            ("Android uchun Google tavsiya qiladigan til?", ["Java", "Kotlin", "Dart", "C#"], 1,
             "2019-yildan Kotlin-first yondashuv."),
        ],
    },
    # ------------------------------------------------------------------- SWIFT
    {
        "slug": "swift", "name": "Swift", "emoji": "🍎",
        "about": (
            "Swift — Apple yaratgan til. iPhone, iPad, Mac, Apple Watch uchun ilovalar shu tilda yoziladi.\n\n"
            "**Xususiyatlari:** xavfsiz, tez, zamonaviy sintaksis. Ishlab chiqish uchun Mac kompyuter kerak."
        ),
        "capabilities": [
            "iOS va iPadOS ilovalar (SwiftUI, UIKit)",
            "macOS, watchOS, visionOS ilovalar",
            "Server tomoni: Vapor",
        ],
        "example": ("swift", '''
struct Mahsulot {
    let nom: String
    let narx: Double
}

let savat = [Mahsulot(nom: "Kitob", narx: 50000),
             Mahsulot(nom: "Ruchka", narx: 3000)]

let jami = savat.reduce(0) { $0 + $1.narx }
print("Jami: \\(jami)")

if let birinchi = savat.first {
    print(birinchi.nom)
}
''', "struct, reduce va optional binding (if let)."),
        "roadmap": [
            "Swift asoslari va optionals",
            "struct va class farqi, protocol",
            "SwiftUI bilan interfeys",
            "Tarmoq so'rovlari (URLSession, async/await)",
            "Ma'lumot saqlash: SwiftData / Core Data",
            "App Store ga joylash",
        ],
        "resources": [
            ("The Swift Programming Language", "https://docs.swift.org/swift-book/"),
            ("Apple Developer — SwiftUI", "https://developer.apple.com/tutorials/swiftui"),
            ("Hacking with Swift", "https://www.hackingwithswift.com/"),
        ],
        "tips": [
            "Optionallarni majburan ochmang (`!`). `if let` yoki `guard let` ishlating.",
            "Imkon bo'lsa `class` emas `struct` ishlating — qiymat tipi xavfsizroq.",
            "Yangi loyihalarni SwiftUI da boshlang.",
            "Asinxron kod uchun callback o'rniga `async/await` ishlating.",
        ],
        "quiz": [
            ("iOS ilova yaratish uchun qaysi kompyuter kerak?", ["Windows", "Mac", "Linux", "Farqi yo'q"], 1,
             "Xcode faqat macOS da ishlaydi."),
            ("Optional qiymatni xavfsiz ochish usuli?", ["value!", "if let", "force", "try!"], 1,
             "if let qiymat bor bo'lsagina blokni bajaradi."),
            ("Apple'ning zamonaviy UI framework'i?", ["UIKit", "SwiftUI", "Cocoa", "Flutter"], 1,
             "SwiftUI — deklarativ UI framework."),
        ],
    },
    # -------------------------------------------------------------------- RUST
    {
        "slug": "rust", "name": "Rust", "emoji": "🦀",
        "about": (
            "Rust — C++ darajasidagi tezlik va xotira xavfsizligini birlashtirgan til. Garbage collector siz ishlaydi.\n\n"
            "**Xususiyatlari:** ownership tizimi xotira xatolarini kompilyatsiyada topadi. O'rganish qiyin, lekin juda qadrlanadi."
        ),
        "capabilities": [
            "Tizim dasturlash va CLI vositalar",
            "Yuqori tezlikdagi backend: Axum, Actix",
            "WebAssembly",
            "Blokcheyn (Solana)",
            "Brauzer va OS komponentlari",
        ],
        "example": ("rust", '''
fn eng_uzun<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

fn main() {
    let sonlar = vec![3, 7, 1];
    let jami: i32 = sonlar.iter().sum();
    println!("Jami: {}", jami);
    println!("{}", eng_uzun("salom", "hi"));
}
''', "Iteratorlar va lifetime ('a) — Rust ning xotira xavfsizligi asosi."),
        "roadmap": [
            "Sintaksis va Cargo",
            "Ownership, borrowing, lifetime",
            "struct, enum, match, Option/Result",
            "Trait va generic",
            "Async (tokio) va web framework (Axum)",
        ],
        "resources": [
            ("The Rust Book", "https://doc.rust-lang.org/book/"),
            ("Rust by Example", "https://doc.rust-lang.org/rust-by-example/"),
            ("Rust yo'l xaritasi", "https://roadmap.sh/rust"),
        ],
        "tips": [
            "`unwrap()` ni faqat prototipda ishlating. Real kodda `?` operatori yoki `match` bilan xatoni qayta ishlang.",
            "Kompilyator xabarlarini diqqat bilan o'qing — Rust da ular juda foydali va yechimni ko'rsatadi.",
            "`cargo clippy` kodingizni yaxshilash bo'yicha maslahat beradi.",
            "Borrow checker bilan kurashmang: avval `clone()` qiling, keyin optimallashtiring.",
        ],
        "quiz": [
            ("Rust paket menejeri nomi?", ["npm", "pip", "cargo", "gem"], 2,
             "cargo — build tizimi va paket menejeri."),
            ("Xatoni yuqoriga uzatuvchi operator?", ["!", "?", "&", "*"], 1,
             "? Result Err bo'lsa uni funksiyadan qaytaradi."),
            ("Rust xotirani qanday boshqaradi?", ["Garbage collector", "Ownership tizimi", "Qo'lda free()", "Reference counting faqat"], 1,
             "Ownership qoidalari kompilyatsiya vaqtida tekshiriladi."),
        ],
    },
    # -------------------------------------------------------------------- DART
    {
        "slug": "dart", "name": "Dart / Flutter", "emoji": "🎯",
        "about": (
            "Dart — Google yaratgan til, asosan Flutter framework bilan ishlatiladi. "
            "Flutter bitta kod bazasidan Android, iOS, web va desktop ilovalar yaratadi.\n\n"
            "**Xususiyatlari:** hot reload, chiroyli UI, bitta kod — ko'p platforma."
        ),
        "capabilities": [
            "Android va iOS ilovalar (bitta koddan)",
            "Web va desktop ilovalar",
            "Startaplar uchun tez MVP",
        ],
        "example": ("dart", '''
import 'package:flutter/material.dart';

void main() => runApp(const MyApp());

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return const MaterialApp(
      home: Scaffold(
        body: Center(child: Text('Salom, Flutter!')),
      ),
    );
  }
}
''', "Flutter'da hamma narsa widget."),
        "roadmap": [
            "Dart asoslari va null safety",
            "Flutter widgetlari: Stateless va Stateful",
            "Layout: Row, Column, Stack, ListView",
            "State management: Provider, Riverpod yoki Bloc",
            "API bilan ishlash (http/dio), mahalliy saqlash",
            "Play Market va App Store ga joylash",
        ],
        "resources": [
            ("Dart hujjatlari", "https://dart.dev/guides"),
            ("Flutter hujjatlari", "https://docs.flutter.dev/"),
            ("Flutter yo'l xaritasi", "https://roadmap.sh/flutter"),
        ],
        "tips": [
            "O'zgarmaydigan widgetlarga `const` qo'shing — qayta chizish kamayadi, ilova tezlashadi.",
            "Katta `build()` metodini kichik widgetlarga bo'ling.",
            "Uzun ro'yxatlar uchun `ListView.builder` ishlating — faqat ko'rinadigan elementlar yaratiladi.",
            "`setState` ni faqat kichik holatlar uchun ishlating; katta ilovada Riverpod yoki Bloc oling.",
        ],
        "quiz": [
            ("Flutter qaysi tilda yoziladi?", ["Kotlin", "Dart", "JavaScript", "Swift"], 1,
             "Flutter ilovalari Dart tilida yoziladi."),
            ("Holati o'zgaradigan widget turi?", ["StatelessWidget", "StatefulWidget", "InheritedWidget", "ConstWidget"], 1,
             "StatefulWidget setState orqali qayta chiziladi."),
            ("Uzun ro'yxat uchun eng samarali widget?", ["Column", "ListView.builder", "Stack", "Wrap"], 1,
             "ListView.builder elementlarni kerak bo'lganda yaratadi."),
        ],
    },
    # --------------------------------------------------------------------- SQL
    {
        "slug": "sql", "name": "SQL", "emoji": "🗄",
        "about": (
            "SQL — ma'lumotlar bazalari bilan ishlash tili. Har qanday backend, analitik yoki data mutaxassisi uchun majburiy bilim.\n\n"
            "**Mashhur bazalar:** PostgreSQL, MySQL, SQLite, Microsoft SQL Server, Oracle."
        ),
        "capabilities": [
            "Ma'lumotlarni saqlash, o'qish, yangilash, o'chirish",
            "Hisobotlar va analitika",
            "Backend ilovalar uchun ma'lumotlar bazasi",
            "Data analyst va BI ishlari",
        ],
        "example": ("sql", '''
-- Har bir mijozning jami xaridi (1 mln so'mdan ko'p)
SELECT c.name, SUM(o.amount) AS jami
FROM customers c
JOIN orders o ON o.customer_id = c.id
WHERE o.created_at >= '2026-01-01'
GROUP BY c.name
HAVING SUM(o.amount) > 1000000
ORDER BY jami DESC
LIMIT 10;
''', "JOIN, GROUP BY va HAVING — eng ko'p ishlatiladigan konstruksiyalar."),
        "roadmap": [
            "SELECT, WHERE, ORDER BY, LIMIT",
            "INSERT, UPDATE, DELETE",
            "JOIN turlari (INNER, LEFT)",
            "GROUP BY, agregat funksiyalar, HAVING",
            "Indekslar, tranzaksiyalar, normalizatsiya",
            "Window functions va so'rovlarni optimallashtirish (EXPLAIN)",
        ],
        "resources": [
            ("SQLBolt (interaktiv)", "https://sqlbolt.com/"),
            ("PostgreSQL hujjatlari", "https://www.postgresql.org/docs/"),
            ("SQL yo'l xaritasi", "https://roadmap.sh/sql"),
        ],
        "tips": [
            "`SELECT *` o'rniga kerakli ustunlarni yozing — tezroq va xavfsizroq.",
            "WHERE va JOIN da tez-tez ishlatiladigan ustunlarga indeks qo'shing.",
            "UPDATE va DELETE dan oldin xuddi shu shart bilan SELECT qilib tekshiring.",
            "Sekin so'rovni tahlil qilish uchun `EXPLAIN ANALYZE` ishlating (PostgreSQL).",
        ],
        "quiz": [
            ("Guruhlangan natijani filtrlash uchun nima ishlatiladi?", ["WHERE", "HAVING", "FILTER", "ORDER BY"], 1,
             "HAVING GROUP BY dan keyin ishlaydi, WHERE esa oldin."),
            ("Ikkala jadvalda mos keladigan qatorlarni qaytaruvchi JOIN?", ["LEFT JOIN", "INNER JOIN", "FULL JOIN", "CROSS JOIN"], 1,
             "INNER JOIN faqat moslik bor qatorlarni qaytaradi."),
            ("Takrorlanmaydigan qiymatlarni olish?", ["UNIQUE", "DISTINCT", "SINGLE", "ONLY"], 1,
             "SELECT DISTINCT dublikatlarni olib tashlaydi."),
        ],
    },
    # -------------------------------------------------------------- HTML / CSS
    {
        "slug": "htmlcss", "name": "HTML / CSS", "emoji": "🌐",
        "about": (
            "HTML sahifa tuzilmasini, CSS esa uning ko'rinishini belgilaydi. Bular dasturlash tili emas, "
            "lekin web dasturlashning birinchi qadami.\n\n"
            "**Kim uchun:** frontend dasturchi, web dizayner va sayt yaratmoqchi bo'lgan har kim."
        ),
        "capabilities": [
            "Sayt sahifalari va landing page",
            "Moslashuvchan (responsive) dizayn",
            "Email shablonlari",
            "Animatsiyalar (CSS transitions, keyframes)",
        ],
        "example": ("html", '''
<section class="card">
  <h2>Salom!</h2>
  <p>Bu Flexbox bilan markazlangan karta.</p>
</section>

<style>
  body { display: flex; justify-content: center;
         align-items: center; min-height: 100vh; }
  .card { padding: 24px; border-radius: 12px;
          box-shadow: 0 4px 20px rgba(0,0,0,.1); }
</style>
''', "Flexbox yordamida elementni sahifa markaziga joylash."),
        "roadmap": [
            "HTML teglari va semantik tuzilma",
            "CSS selektorlar, box model",
            "Flexbox va Grid",
            "Responsive dizayn va media query",
            "Tailwind CSS yoki SASS",
            "Keyingi qadam: JavaScript",
        ],
        "resources": [
            ("MDN — HTML", "https://developer.mozilla.org/en-US/docs/Web/HTML"),
            ("MDN — CSS", "https://developer.mozilla.org/en-US/docs/Web/CSS"),
            ("Flexbox Froggy (o'yin)", "https://flexboxfroggy.com/"),
            ("CSS Grid Garden (o'yin)", "https://cssgridgarden.com/"),
        ],
        "tips": [
            "Semantik teglardan foydalaning: `header`, `nav`, `main`, `footer` — SEO va accessibility uchun foydali.",
            "Barcha elementlarga `box-sizing: border-box` bering — o'lchamlarni hisoblash osonlashadi.",
            "Rasmlarga har doim `alt` yozing.",
            "Avval mobil versiyani yozing (mobile-first), keyin katta ekranlar uchun media query qo'shing.",
        ],
        "quiz": [
            ("Elementlarni bir qatorda joylash uchun eng qulay CSS usuli?", ["float", "Flexbox", "position: absolute", "table"], 1,
             "display: flex elementlarni qatorga joylaydi."),
            ("Sahifaning asosiy mazmuni uchun semantik teg?", ["<div>", "<main>", "<span>", "<body>"], 1,
             "<main> sahifaning asosiy kontentini bildiradi."),
            ("Ekran o'lchamiga qarab uslub berish uchun nima ishlatiladi?", ["@import", "@media", "@font-face", "@keyframes"], 1,
             "@media query ekran kengligiga qarab CSS qo'llaydi."),
        ],
    },
]

GENERAL_TIPS: list[str] = [
    "Kod yozishdan oldin masalani qog'ozda yoki izohda qadam-baqadam tushuntirib chiqing.",
    "Git ni birinchi kundan o'rganing. Har bir mantiqiy o'zgarishdan keyin commit qiling.",
    "O'zgaruvchilarga ma'noli nom bering: `x` emas, `user_count`.",
    "Xato xabarini to'liq o'qing — ko'pincha javob o'sha yerda yozilgan bo'ladi.",
    "Har kuni oz bo'lsa ham kod yozing. Muntazamlik iste'doddan muhimroq.",
    "Portfolio uchun GitHub da 2–3 ta to'liq tugallangan loyiha 10 ta chala loyihadan yaxshiroq.",
    "Ingliz tilini o'rganing — hujjatlar va eng yaxshi manbalar asosan ingliz tilida.",
]
