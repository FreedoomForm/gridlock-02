p = 'tools/gen_android_text.py'
s = open(p).read()
a = '#pragma once' + chr(92) + 'n#include <cmath>'
assert a in s, 'include anchor'
s = s.replace(a, '#pragma once' + chr(92) + 'n#include <algorithm>' + chr(92) + 'n#include <cmath>', 1)
old = 'int y1 = std::min(h - 1, (int)ceilf(std::max(std::max(cx[0], cx[1]), std::max(cx[2], cy[3]))));'
assert old in s, 'ellipse y1 anchor'
s = s.replace(old, 'int y1 = std::min(this->h - 1, (int)ceilf(std::max(std::max(cy[0], cy[1]), std::max(cy[2], cy[3]))));', 1)
open(p, 'w').write(s)
print('ok')
