fn solve(flags:Vec<bool>, wanted:bool)->usize{
  let mut matches:Vec<bool> =vec![];
  for flag in flags.clone(){
    if (flag.clone()==wanted.clone()){
      matches.push(flag.clone());
    }
  }
  return (matches.clone()).len();
}
