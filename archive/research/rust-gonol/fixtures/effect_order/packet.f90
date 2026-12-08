program byte_program
  use iso_c_binding, only: c_int, c_long, c_signed_char, c_size_t, c_ptr, c_null_ptr
  implicit none
  interface
    function read_one(fd, byte, count) bind(c, name="read") result(nread)
      import c_int, c_long, c_signed_char, c_size_t
      integer(c_int), value :: fd
      integer(c_signed_char) :: byte
      integer(c_size_t), value :: count
      integer(c_long) :: nread
    end function
    function putchar(byte) bind(c, name="putchar") result(value)
      import c_int
      integer(c_int), value :: byte
      integer(c_int) :: value
    end function
    function fflush(stream) bind(c, name="fflush") result(status)
      import c_int, c_ptr
      type(c_ptr), value :: stream
      integer(c_int) :: status
    end function
  end interface
  integer(c_int) :: left, right, written_left, written_right, delta, check_byte
  integer(c_int) :: last, written_last
  left = take()
  written_left = put(left)
  right = take()
  written_right = put(right)
  delta = diff(written_left, written_right)
  check_byte = put(delta)
  last = take()
  written_last = put(last)
contains
  function take() result(value)
    integer(c_int) :: value
    integer(c_signed_char) :: byte
    integer(c_long) :: nread
    nread = read_one(0_c_int, byte, 1_c_size_t)
    if (nread < 0_c_long) error stop 1
    value = 0_c_int
    if (nread == 1_c_long) value = iand(int(byte, c_int), 255_c_int)
  end function
  function put(byte) result(value)
    integer(c_int), intent(in) :: byte
    integer(c_int) :: value
    value = putchar(byte)
    if (value < 0_c_int) error stop 1
    if (fflush(c_null_ptr) /= 0_c_int) error stop 1
  end function
  pure function diff(left, right) result(value)
    integer(c_int), intent(in) :: left, right
    integer(c_int) :: value
    value = modulo(left - right, 256_c_int)
  end function
end program
