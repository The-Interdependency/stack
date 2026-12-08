STDIN.binmode
STDOUT.binmode
def take()
  STDIN.sysread(1).getbyte(0)
rescue EOFError
  0
end
def put(value)
  STDOUT.write([value].pack("C"))
  STDOUT.flush
  value
end
def diff(left, right)
  (left - right) & 255
end
def run()
  first = put(take())
  put(diff(first, put(take())))
  put(take())
end
run()
