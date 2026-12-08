def mark(label, value)
  print label
  value
end

def pair(left, right)
  10 * left + right
end

def probe(name, a, b, c)
  case name
  when "arguments" then pair(mark("L", a), mark("R", b))
  when "precedence" then mark("A", a) + mark("B", b) * mark("C", c)
  when "grouped" then (mark("A", a) + mark("B", b)) * mark("C", c)
  when "subtract" then mark("A", a) - mark("B", b) - mark("C", c)
  when "subtract_right" then mark("A", a) - (mark("B", b) - mark("C", c))
  when "and_skip" then false && mark("X", c > 0)
  when "and_take" then true && mark("X", c > 0)
  when "or_skip" then true || mark("X", c > 0)
  when "or_take" then false || mark("X", c > 0)
  when "assignment", "value_first"
    cells = [-1, -1]
    if name == "assignment"
      cells[mark("I", a % 2)] = mark("V", b)
    else
      value = mark("V", b)
      cells[mark("I", a % 2)] = value
    end
    cells[a % 2]
  when "sequenced"
    left = mark("L", a)
    right = mark("R", b)
    pair(left, right)
  when "guarded"
    value = false
    value = mark("X", c > 0) if a < b
    value
  when "swapped"
    right = mark("R", b)
    left = mark("L", a)
    pair(left, right)
  when "eager"
    value = mark("X", c > 0)
    false && value
  else raise ArgumentError, name
  end
end

value = probe(ARGV[0], *ARGV.drop(1).map { |v| Integer(v) })
value = value ? 1 : 0 unless value.is_a?(Integer)
puts ":#{value}"
