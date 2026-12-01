"""Open public streaming entry pages for manual testing. Never signs users in."""
import argparse
import shutil
import subprocess
import sys
import webbrowser

SERVICES = (
    ('YouTube', 'https://www.youtube.com/'),
    ('Prime Video', 'https://www.primevideo.com/'),
    ('HBO Max', 'https://www.hbomax.com/'),
    ('Hulu', 'https://www.hulu.com/'),
    ('Peacock', 'https://www.peacocktv.com/'),
    ('Paramount+', 'https://www.paramountplus.com/'),
    ('Tubi', 'https://tubitv.com/'),
    ('Plex Movies & Shows', 'https://app.plex.tv/desktop/#!/media/tv.plex.provider.vod?source=movies'),
)
BROWSERS = {'brave': ('brave-browser', 'brave'), 'chrome': ('google-chrome', 'google-chrome-stable'),
            'edge': ('microsoft-edge', 'microsoft-edge-stable'), 'firefox': ('firefox',)}
FLATPAKS = {'brave': 'com.brave.Browser', 'chrome': 'com.google.Chrome',
            'edge': 'com.microsoft.Edge', 'firefox': 'org.mozilla.firefox'}

def browser_command(browser):
    for name in BROWSERS[browser]:
        executable = shutil.which(name)
        if executable:
            return [executable]
    flatpak = shutil.which('flatpak')
    if flatpak:
        try:
            result = subprocess.run([flatpak, 'info', '--user', FLATPAKS[browser]], capture_output=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            return None
        if result.returncode == 0:
            return [flatpak, 'run', FLATPAKS[browser]]
    return None

def launch(browser='brave'):
    command = browser_command(browser)
    urls = [url for _, url in SERVICES]
    if command:
        subprocess.Popen(command + (['--new-window'] if browser != 'firefox' else ['-new-window']) + urls)
    else:
        for url in urls:
            webbrowser.open_new_tab(url)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', choices=BROWSERS, default='brave')
    parser.add_argument('--list', action='store_true', help='Print the test destinations without opening them')
    args = parser.parse_args()
    if args.list:
        for name, url in SERVICES: print(f'{name}: {url}')
    else: launch(args.browser)

if __name__ == '__main__': main()
