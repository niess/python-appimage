import platform
import shlex
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from python_appimage.__main__ import main
from python_appimage.appimage import build
from python_appimage.commands.build import app


class BuildAppNameTest(unittest.TestCase):
    def test_destination_with_spaces(self):
        destination = "My App-x86_64.AppImage"
        with patch.object(build, 'ensure_appimagetool', return_value='appimagetool'), \
                patch.object(build.subprocess, 'run'), patch.object(build.subprocess, 'Popen') as popen:
            popen.return_value.stdout.readline.return_value = b''
            popen.return_value.poll.return_value = 0
            build.build_appimage(destination=destination)
        args = shlex.split(popen.call_args.args[0])
        self.assertEqual(args[-1], destination)

    def test_output_name(self):
        base = 'python3.12.0-cp312-cp312-manylinux2014_x86_64.AppImage'
        cases = [
            (False, [], 'recipe'),
            (False, ['-n', 'custom'], 'custom'),
            (True, [], 'DesktopName'),
            (True, ['--name', 'My App'], 'My App'),
            (True, ['-n', 'custom', '--no-packaging'], 'custom'),
        ]
        for desktop, options, expected in cases:
            with self.subTest(desktop=desktop, options=options), TemporaryDirectory() as tmp:
                recipe = Path(tmp) / 'recipe'
                recipe.mkdir()
                if desktop:
                    (recipe / 'app.desktop').write_text('[Desktop Entry]\nName=DesktopName\n')
                    (recipe / 'app.appdata.xml').write_text('<component/>')

                args = ['python-appimage', 'build', 'app', '-b', base, str(recipe)] + options
                with patch.object(sys, 'argv', args), patch.object(app, 'system'), \
                        patch.object(app.os, 'symlink'), patch.object(app, 'copy_file'), \
                        patch.object(app, 'copy_tree') as copy_tree, \
                        patch.object(app, 'build_appimage') as package:
                    main()

                output = expected + '-' + platform.machine()
                if '--no-packaging' in options:
                    copy_tree.assert_called_once_with('AppDir', Path.cwd() / output)
                    package.assert_not_called()
                else:
                    package.assert_called_once_with(destination=output + '.AppImage')
