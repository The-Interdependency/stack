"""Termux-friendly spawning panel with optional read-only public GitHub status."""

import argparse
import sys
import textwrap

try:
    import curses
except ImportError:  # Plain mode also works with Python builds without ncurses.
    curses = None

from github_status import StatusError, repository_status
from spawn_trial import Call, Denied, Spawn, example_trial


# The button help and the plain command help share these descriptions.
ACTIONS = {
    'lookup': 'lookup [word] — call the catalog API fixture. Default: cedar.',
    'readback': 'readback [text] — call the model API fixture as the operator.',
    'grant': 'Give the scripted model access to spawn and both fixture APIs.',
    'spawn': 'As operator, start a fixture child that spawns a catalog lookup and reads back its reply.',
    'delegate': 'Give the same spawn command to the scripted model through the current grant.',
    'revoke': 'Take back model control. A later delegate attempts the old grant and records the refusal.',
    'replies': 'replies [run ID] — show outcomes for one run, or all runs when omitted.',
    'quit': 'End this in-memory trial.',
}


class Panel:
    def __init__(self, live_github=False):
        self.actions = ACTIONS.copy()
        self.label = 'Offline fixture'
        sources = {}
        if live_github:
            sources['github-api'] = repository_status
            self.actions['github'] = 'github [stack|a0|skill-lib] — fetch public repository status. Default: stack.'
            self.label = 'Fixture + live GitHub'
        self.trial = example_trial(sources)
        self.fixture_scope = frozenset({'spawn', 'catalog-api', 'model-api'})
        self.model = None
        self.granted = False
        self.run_filter = ''
        self.finished = False
        self.note = 'Ready.'

    def command(self, line):
        cmd, _, arg = line.strip().partition(' ')
        arg = arg.strip()
        if cmd == 'help':
            self.note = (self.actions.get(arg, 'Unknown action.') if arg else
                         ' | '.join(self.actions) + ' | help [action]')
            return
        if cmd not in self.actions or (arg and cmd not in ('lookup', 'readback', 'replies', 'github')):
            self.note = 'Unknown command or argument. Type help.'
            return
        try:
            if cmd == 'lookup':
                self.note = self.trial.human(Call('catalog-api', arg or 'cedar'))
            elif cmd == 'readback':
                self.note = self.trial.human(Call('model-api', arg or 'cedar'))
            elif cmd == 'github':
                self.note = self.trial.human(Call('github-api', arg or 'stack'))
            elif cmd == 'grant':
                self.model = self.trial.grant(self.fixture_scope)
                self.granted = True
                self.note = 'Granted spawn, catalog-api and model-api to the fixture model.'
            elif cmd in ('spawn', 'delegate'):
                if cmd == 'delegate' and self.model is None:
                    self.note = 'Grant control first.'
                    return
                dispatch = self.trial.human if cmd == 'spawn' else self.model
                self.note = dispatch(Spawn('summarize', self.fixture_scope))
            elif cmd == 'revoke':
                self.trial.revoke()
                self.granted = False
                self.note = 'Model control revoked.'
            elif cmd == 'replies':
                if arg and arg not in {run.id for run in self.trial.runs}:
                    self.note = 'Unknown run. Available: ' + ', '.join(run.id for run in self.trial.runs)
                    return
                self.run_filter = arg
                self.note = 'Showing ' + (arg or 'all runs') + '.'
            elif cmd == 'quit':
                self.finished = True
                self.note = 'Trial closed.'
        except Denied as error:
            self.note = f'Denied: {error}'
        except StatusError as error:
            self.note = str(error)

    def outcomes(self, start=0):
        for event in self.trial.events[start:]:
            if event['status'] == 'requested' or (self.run_filter and self.run_filter != event['run_id']):
                continue
            child = ' -> ' + event['child_run_id'] if 'child_run_id' in event else ''
            yield (f"{event['run_id']}/{event['call_id']}{child} {event['actor']} "
                   f"{event['source']} {event['status']}: {event.get('result', event.get('reason', ''))}")


def plain(panel):
    print(panel.label + '. Commands: ' + ' | '.join(panel.actions) + ' | help [action]')
    if sys.stdin.isatty():
        print('> ', end='', flush=True)
    for line in sys.stdin:
        before = len(panel.trial.events)
        panel.command(line)
        print(panel.note)
        start = 0 if line.split()[:1] == ['replies'] else before
        for result in panel.outcomes(start):
            print(result)
        if panel.finished:
            break
        if sys.stdin.isatty():
            print('> ', end='', flush=True)


def screen(win, panel):
    keys = list(panel.actions)
    focus, expanded, command, offset = 0, None, '', 0
    try:
        curses.mousemask(curses.ALL_MOUSE_EVENTS)
    except curses.error:
        pass
    while not panel.finished:
        rows, width = win.getmaxyx()
        cols = min(4, max(1, (width - 1) // 13))
        y = 1 + (len(keys) + cols - 1) // cols
        if width < 24 or rows < y + 8:
            return False
        win.erase()
        def write(y, text, attr=0):
            win.addnstr(y, 0, text, width - 1, attr)
        write(0, f'{panel.label} | {panel.trial.remaining} units | model {"on" if panel.granted else "off"}', curses.A_BOLD)
        # Compact controls into rows while keeping every button and help target visible.
        cell = (width - 1) // cols
        for index, cmd in enumerate(keys):
            row, col = divmod(index, cols)
            win.addstr(1 + row, col * cell, f'[{cmd}] ?', curses.A_REVERSE if index == focus else 0)
        if expanded is not None:
            for part in textwrap.wrap(panel.actions[keys[expanded]], width - 1):
                if y >= rows - 5:
                    break
                write(y, part)
                y += 1
        write(y, f'Replies / {panel.run_filter or "all runs"}', curses.A_BOLD)
        y += 1
        history = [part for result in panel.outcomes() for part in textwrap.wrap(result, width - 1)]
        room = max(0, rows - 3 - y)
        offset = min(offset, max(0, len(history) - room))
        end = len(history) - offset
        for pos, part in enumerate(history[max(0, end - room):end]):
            write(y + pos, part)
        write(rows - 3, panel.note)
        write(rows - 2, 'Tab select  Enter run  ? help  PgUp/PgDn replies')
        write(rows - 1, '> ' + command[-(width - 4):])
        win.refresh()
        key = win.get_wch()
        if key == curses.KEY_MOUSE:
            try:
                _, x, mouse_y, _, state = curses.getmouse()
            except curses.error:
                continue
            i = (mouse_y - 1) * cols + x // cell
            if state & curses.BUTTON1_CLICKED and mouse_y >= 1 and x // cell < cols and 0 <= i < len(keys):
                focus = i
                if x % cell <= len(keys[i]) + 1:
                    panel.command(keys[i])
                    offset = 0
                else:
                    expanded = None if expanded == i else i
        elif key in ('\t', curses.KEY_RIGHT, curses.KEY_DOWN):
            focus = (focus + 1) % len(keys)
        elif key in (curses.KEY_BTAB, curses.KEY_LEFT, curses.KEY_UP):
            focus = (focus - 1) % len(keys)
        elif key in ('\n', '\r', curses.KEY_ENTER):
            panel.command(command or keys[focus])
            command = ''
            offset = 0
        elif key == '?' and not command:
            expanded = None if expanded == focus else focus
        elif key in (curses.KEY_PPAGE, curses.KEY_NPAGE):
            offset = max(0, offset + (max(1, room) if key == curses.KEY_PPAGE else -max(1, room)))
        elif key in ('\b', '\x7f', curses.KEY_BACKSPACE):
            command = command[:-1]
        elif isinstance(key, str) and key.isprintable():
            command += key
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plain', action='store_true', help='Use the scrolling command prompt.')
    parser.add_argument('--live-github', action='store_true',
                        help='Add a human-only action for public GitHub repository status.')
    args = parser.parse_args()
    panel = Panel(live_github=args.live_github)
    if curses and not args.plain and sys.stdin.isatty() and sys.stdout.isatty():
        try:
            if curses.wrapper(screen, panel):
                return
        except curses.error:
            pass
    plain(panel)


if __name__ == '__main__':
    main()
