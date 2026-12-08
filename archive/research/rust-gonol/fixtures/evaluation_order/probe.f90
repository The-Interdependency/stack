program order_probe
    implicit none
    character(16) :: name
    integer :: a, b, c, left, right, result
    logical :: value
    call get_command_argument(1, name)
    a = argument(2)
    b = argument(3)
    c = argument(4)
    select case (name)
    case ('arguments')
        result = pair(mark('L', a), mark('R', b))
    case ('precedence')
        result = mark('A', a) + mark('B', b) * mark('C', c)
    case ('grouped')
        result = (mark('A', a) + mark('B', b)) * mark('C', c)
    case ('subtract')
        result = mark('A', a) - mark('B', b) - mark('C', c)
    case ('subtract_right')
        result = mark('A', a) - (mark('B', b) - mark('C', c))
    case ('and_skip')
        value = .false. .and. flag(c)
        result = merge(1, 0, value)
    case ('and_take')
        value = .true. .and. flag(c)
        result = merge(1, 0, value)
    case ('or_skip')
        value = .true. .or. flag(c)
        result = merge(1, 0, value)
    case ('or_take')
        value = .false. .or. flag(c)
        result = merge(1, 0, value)
    case ('assignment', 'value_first')
        block
            integer :: cells(0:1), item
            cells = -1
            if (name == 'assignment') then
                cells(mark('I', mod(a, 2))) = mark('V', b)
            else
                item = mark('V', b)
                cells(mark('I', mod(a, 2))) = item
            end if
            result = cells(mod(a, 2))
        end block
    case ('sequenced')
        left = mark('L', a)
        right = mark('R', b)
        result = pair(left, right)
    case ('guarded')
        value = .false.
        if (a < b) value = flag(c)
        result = merge(1, 0, value)
    case ('swapped')
        right = mark('R', b)
        left = mark('L', a)
        result = pair(left, right)
    case ('eager')
        value = flag(c)
        result = merge(1, 0, .false. .and. value)
    case default
        stop 2
    end select
    write(*, '(a,i0)') ':', result
contains
    integer function argument(index)
        integer, intent(in) :: index
        character(16) :: text
        call get_command_argument(index, text)
        read(text, *) argument
    end function
    integer function mark(label, n)
        character, intent(in) :: label
        integer, intent(in) :: n
        write(*, '(a)', advance='no') label
        mark = n
    end function
    logical function flag(n)
        integer, intent(in) :: n
        write(*, '(a)', advance='no') 'X'
        flag = n > 0
    end function
    integer function pair(x, y)
        integer, intent(in) :: x, y
        pair = 10 * x + y
    end function
end program
