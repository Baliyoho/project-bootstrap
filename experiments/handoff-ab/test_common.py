"""common.out() 保留第一行開頭的空白：status --porcelain 的前兩欄是狀態，砍掉會切錯檔名。"""
from pathlib import Path
import tempfile
import unittest

from common import git, out, write_lf


class OutTest(unittest.TestCase):
    def test_porcelain_first_line_keeps_leading_space(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, 'init', '-q')
            git(repo, 'config', 'user.name', 'Test')
            git(repo, 'config', 'user.email', 'test@example.invalid')
            write_lf(repo / 'src' / 'a.py', 'x = 1\n')
            git(repo, 'add', 'src/a.py')
            git(repo, 'commit', '-qm', 'init')
            self.assertEqual(out(repo, 'status', '--porcelain'), '')
            write_lf(repo / 'src' / 'a.py', 'x = 2\n')
            write_lf(repo / 'new.txt', 'n\n')
            lines = out(repo, 'status', '--porcelain').splitlines()
            self.assertEqual(lines, [' M src/a.py', '?? new.txt'])


if __name__ == '__main__':
    unittest.main()
