"""Read-only Arctic Shift search. A completed cursor covers the archive, not Reddit."""
import gzip
import hashlib
import json
import os
import re
import tempfile
import time
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = 'https://arctic-shift.photon-reddit.com/api/'
DAY = 86400


def request(url):
    req = Request(url, headers={'User-Agent': 'reddit-topic-research/1.0 (local research)'})
    with urlopen(req, timeout=40) as response:
        return json.load(response)


def delay(headers, now):
    values = []
    for name in ('Retry-After', 'X-RateLimit-Reset', 'X-RateLimit-Reset-At'):
        value = (headers or {}).get(name)
        if not value:
            continue
        try:
            n = float(value)
            if name.endswith('-At'):
                n = (n / 1000 if n > 1e11 else n) - now
            values.append(n)
        except ValueError:
            try:
                values.append(parsedate_to_datetime(value).timestamp() - now)
            except (ValueError, TypeError, OverflowError):
                pass
    return max([0] + values)


class Unavailable(Exception):
    pass


def unpack(payload):
    if (not isinstance(payload, dict) or payload.get('error') or
            not isinstance(payload.get('data'), list) or
            not all(isinstance(x, dict) for x in payload['data'])):
        raise ValueError('无效响应或服务端错误')
    return payload['data']


class Client:
    def __init__(self, directory, mode='normal', retries=3, fetch=request):
        self.directory = Path(directory)
        self.mode, self.retries, self.fetch = mode, retries, fetch
        self.directory.mkdir(parents=True, exist_ok=True)
        self.next_time = 0
        self.halt = ''
        self.audit = []
        self.calls = 0
        self.pause = self.directory / 'retry-after'

    def read(self, kind, params):
        url = ROOT + kind + ('/ids?' if 'ids' in params else '/search?') + urlencode(sorted(params.items()), safe=',')
        path = self.directory / (hashlib.sha256(url.encode()).hexdigest() + '.json.gz')
        event = dict(url=url, source='失败', seconds=None, rows='', error='', attempts=0)
        self.audit.append(event)
        if self.mode != 'refresh' and path.exists():
            try:
                with gzip.open(path, 'rt', encoding='utf8') as f:
                    item = json.load(f)
                if item['url'] != url:
                    raise ValueError
                rows = unpack(item)
                event.update(source='缓存', seconds=int(item['seconds']), rows=len(rows))
                return rows
            except (KeyError, TypeError, ValueError, OSError, EOFError):
                pass
        if self.mode == 'offline' or self.halt:
            event['error'] = self.halt or '离线缓存缺失或损坏'
            raise Unavailable(event['error'])
        if self.pause.is_file():
            self.next_time = max(self.next_time, float(self.pause.read_text()))
        for i in range(self.retries + 1):
            wait = self.next_time - time.time()
            if wait > 120:
                self.halt = '等待服务限流重置后再运行'
                event['error'] = self.halt
                break
            if wait > 0:
                time.sleep(wait)
            self.calls += 1
            event['attempts'] += 1
            self.next_time = time.time() + 0.8
            backoff = 2 ** (i + 1)
            try:
                rows = unpack(self.fetch(url))
            except HTTPError as exc:
                code = exc.code
                detail = exc.read(400).decode('utf8', 'replace').lower()
                event['error'] = 'HTTP ' + str(code)
                if code == 429:
                    backoff = max(backoff, delay(exc.headers, time.time()) or 60) + 1
                    self.pause.write_text(str(time.time() + backoff))
                    if i == self.retries:
                        self.halt = '限流，稍后续跑'
                elif code in (401, 403):
                    self.halt = event['error']
                    break
                elif code not in (408, 500, 502, 503, 504) and not (
                        code == 422 and ('timeout' in detail or 'timed out' in detail)):
                    break
                else:
                    backoff = max(backoff, delay({'Retry-After': (exc.headers or {}).get('Retry-After')}, time.time()))
            except (OSError, HTTPException, ValueError) as exc:
                event['error'] = type(exc).__name__ + ' ' + str(exc)[:120]
            else:
                stamp = int(time.time())
                event.update(source='在线', seconds=stamp, rows=len(rows), error='')
                with tempfile.NamedTemporaryFile(dir=self.directory, delete=False) as tmp:
                    with gzip.open(tmp, 'wt', encoding='utf8') as f:
                        json.dump(dict(url=url, seconds=stamp, data=rows), f, ensure_ascii=False)
                os.replace(tmp.name, path)
                return rows
            self.next_time = time.time() + backoff
        raise Unavailable(event['error'])


def ident(value, kind):
    s = str(value or '').lower().removeprefix('t3_' if kind == 'posts' else 't1_')
    return s if re.fullmatch('[a-z0-9]+', s) else ''


def scan(client, kind, key, start, end, page_size, cap, chunk_days=7):
    """Overlap a second on every full page. Never skip a saturated second."""
    data, issues, history = {}, [], []
    exhausted = True
    count = 0
    selector = 'subreddit' if kind == 'posts' else 'link_id'
    for lo in range(start, end, DAY * chunk_days):
        hi = min(lo + DAY * chunk_days, end)
        cursor = lo
        complete = False
        first = len(client.audit)
        while not cap or count < cap:
            try:
                batch = client.read(kind, {selector: key, 'after': cursor - 1,
                                    'before': hi, 'sort': 'asc', 'limit': page_size})
            except Unavailable as e:
                issues.append(str(e))
                break
            count += 1
            if page_size != 'auto' and len(batch) > page_size:
                issues.append('页长超过请求值')
                break
            last = cursor - 1
            for row in batch:
                try:
                    ts = int(row['created_utc'])
                except (KeyError, TypeError, ValueError):
                    issues.append('缺时间')
                    continue
                if ts < last or ts > hi:
                    issues.append('返回顺序或时间异常')
                last = ts
                if not lo <= ts < hi:
                    continue
                rid = ident(row.get('id'), kind)
                parent = (str(row.get('subreddit')).lower() if kind == 'posts'
                          else ident(row.get('link_id'), 'posts'))
                if not rid or parent != key.lower():
                    issues.append('ID 或归属异常')
                    continue
                data[rid] = row
            if len(batch) < (100 if page_size == 'auto' else page_size) or last >= hi:
                complete = True
                break
            if last <= cursor:
                issues.append('同秒满页或游标停滞')
                break
            cursor = last
        else:
            issues.append('达到分页上限')
        events = client.audit[first:]
        history.append((lo, hi, complete, min((x['seconds'] for x in events
                                                if x['seconds'] is not None), default=0)))
        if not complete:
            exhausted = False
            break
    return data, list(dict.fromkeys(issues)), history, exhausted and not issues
