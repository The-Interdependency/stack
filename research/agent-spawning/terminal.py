"""Termux-friendly spawning panel with optional read-only public GitHub status."""

import argparse
import json
import sys
import unicodedata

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
    'inspect': 'inspect [call ID] — see arguments, lineage and outcome. Default: latest request.',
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
        self.inspected = ''
        self.finished = False
        self.note = 'Ready.'

    def command(self, line):
        cmd, _, arg = line.strip().partition(' ')
        arg = arg.strip()
        self.inspected = ''
        if cmd == 'help':
            self.note = (self.actions.get(arg, 'Unknown action.') if arg else
                         ' | '.join(self.actions) + ' | help [action]')
            return
        if cmd not in self.actions or (arg and cmd not in ('lookup', 'readback', 'replies', 'inspect', 'github')):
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
            elif cmd == 'inspect':
                requests = [e['call_id'] for e in self.trial.events if e['status'] == 'requested']
                if not requests or (arg and arg not in requests):
                    self.note = 'Unknown call.' if requests else 'No calls yet.'
                    return
                self.inspected = arg or requests[-1]
                self.note = 'Inspecting ' + self.inspected + '.'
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

    def details(self):
        events = [e for e in self.trial.events if e['call_id'] == self.inspected]
        request = events[0]
        parents = {run.id: run.parent for run in self.trial.runs}
        lineage = [request['run_id']]
        while parents[lineage[-1]]:
            lineage.append(parents[lineage[-1]])
        yield f"Call {self.inspected} | run {request['run_id']} | depth {request['depth']}"
        yield 'Lineage: ' + ' -> '.join(reversed(lineage))
        yield f"Actor: {request['actor']} | Source: {request['source']}"
        yield 'Request: ' + json.dumps(request['request'], ensure_ascii=False)
        for event in events[1:]:
            if 'child_run_id' in event:
                yield 'Child: ' + event['child_run_id']
            yield f"{event['status'].capitalize()}: {event.get('result', event.get('reason', ''))}"


def plain(panel):
    print(panel.label + '. Commands: ' + ' | '.join(panel.actions) + ' | help [action]')
    if sys.stdin.isatty():
        print('> ', end='', flush=True)
    for line in sys.stdin:
        before = len(panel.trial.events)
        panel.command(line)
        print(panel.note)
        start = 0 if line.split()[:1] == ['replies'] else before
        for result in (panel.details() if panel.inspected else panel.outcomes(start)):
            print(result)
        if panel.finished:
            break
        if sys.stdin.isatty():
            print('> ', end='', flush=True)


def cell_rows(characters, columns):
    """Split display text between characters without overflowing a terminal row."""
    row, width = [], 0
    for char in characters:
        if char == '\n':
            yield ''.join(row)
            row, width = [], 0
            continue
        cells = 2 if unicodedata.east_asian_width(char) in ('W', 'F') else 1
        if unicodedata.category(char) in ('Mn', 'Me', 'Cf'):
            cells = 0
        if width + cells > columns:
            yield ''.join(row)
            row, width = [], 0
        row.append(char)
        width += cells
    yield ''.join(row)


def screen(win, panel):
    keys = list(panel.actions)
    focus, expanded, command, offset = 0, None, '', 0
    previous_inspection = ''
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
            win.addstr(y, 0, next(cell_rows(text, width - 1)), attr)
        write(0, f'{panel.label} | {panel.trial.remaining} units | model {"on" if panel.granted else "off"}', curses.A_BOLD)
        # Compact controls into rows while keeping every button and help target visible.
        cell = (width - 1) // cols
        for index, cmd in enumerate(keys):
            row, col = divmod(index, cols)
            win.addstr(1 + row, col * cell, f'[{cmd}] ?', curses.A_REVERSE if index == focus else 0)
        if expanded is not None:
            for part in cell_rows(panel.actions[keys[expanded]], width - 1):
                if y >= rows - 5:
                    break
                write(y, part)
                y += 1
        title = 'Inspect ' + panel.inspected if panel.inspected else f'Replies / {panel.run_filter or "all runs"}'
        write(y, title, curses.A_BOLD)
        y += 1
        lines = panel.details() if panel.inspected else panel.outcomes()
        history = [part for result in lines for part in cell_rows(result, width - 1)]
        room = max(0, rows - 3 - y)
        if panel.inspected and panel.inspected != previous_inspection:
            offset = max(0, len(history) - room)
        previous_inspection = panel.inspected
        offset = min(offset, max(0, len(history) - room))
        end = len(history) - offset
        for pos, part in enumerate(history[max(0, end - room):end]):
            write(y + pos, part)
        write(rows - 3, panel.note)
        write(rows - 2, 'Tab/Enter  ? help  [ ] scroll')
        tail = next(cell_rows(reversed(command), width - 3))[::-1]
        write(rows - 1, '> ' + tail)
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
        elif key in (curses.KEY_PPAGE, curses.KEY_NPAGE) or (not command and key in ('[', ']')):
            offset = max(0, offset + (max(1, room) if key in (curses.KEY_PPAGE, '[') else -max(1, room)))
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
