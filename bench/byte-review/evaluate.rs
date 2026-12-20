//! Evaluate a checked expression on the complete domain of one byte.
//! The first line is the unsigned computation type. Each later line describes
//! one operation. Operands are zero-based references to earlier rows.
use std::io::{self, Read};

type ByteTable = [u64; 256];

#[derive(Clone, Copy)]
enum Width {
    Byte,
    Wide,
}

impl Width {
    fn mask(self) -> u64 {
        match self {
            Self::Byte => u8::MAX.into(),
            Self::Wide => u64::MAX,
        }
    }

    fn shift_count(self, amount: u64) -> u32 {
        let bits = self.mask().count_ones();
        (amount % u64::from(bits)) as u32
    }

    fn binary(self, op: &str, a: u64, b: u64) -> Result<u64, String> {
        // Compute in u64, then wrap to the expression width at every node.
        let result = match op {
            "+" => a.wrapping_add(b),
            "-" => a.wrapping_sub(b),
            "*" => a.wrapping_mul(b),
            "/" => a.checked_div(b).ok_or("division by zero")?,
            "%" => a.checked_rem(b).ok_or("remainder by zero")?,
            "&" => a & b,
            "|" => a | b,
            "^" => a ^ b,
            "<<" => a << self.shift_count(b),
            ">>" => a >> self.shift_count(b),
            "min" => a.min(b),
            "max" => a.max(b),
            "==" => u64::from(a == b),
            "!=" => u64::from(a != b),
            "<" => u64::from(a < b),
            "<=" => u64::from(a <= b),
            ">" => u64::from(a > b),
            ">=" => u64::from(a >= b),
            _ => return Err(format!("unknown binary operator {op}")),
        };
        Ok(result & self.mask())
    }
}

fn evaluate_row(line: &str, width: Width, previous: &[ByteTable]) -> Result<ByteTable, String> {
    let operand = |id: &str| {
        let index = id.parse::<usize>().map_err(|_| "invalid operand ID")?;
        previous.get(index).ok_or("expected an earlier row")
    };

    let fields: Vec<_> = line.split_whitespace().collect();
    match fields.as_slice() {
        ["load"] => Ok(std::array::from_fn(|byte| byte as u64)),
        ["const", literal] => {
            let value = literal.parse::<u64>().map_err(|_| "invalid constant")?;
            if value > width.mask() {
                return Err("constant exceeds computation width".into());
            }
            Ok([value; 256])
        }
        ["select", condition, yes, no] => {
            let condition = operand(condition)?;
            let yes = operand(yes)?;
            let no = operand(no)?;
            Ok(std::array::from_fn(|i| {
                if condition[i] != 0 {
                    yes[i]
                } else {
                    no[i]
                }
            }))
        }
        [operator, left, right] => {
            let left = operand(left)?;
            let right = operand(right)?;
            let mut values = [0; 256];
            for i in 0..256 {
                values[i] = width.binary(operator, left[i], right[i])?;
            }
            Ok(values)
        }
        _ => Err("invalid operation or arity".into()),
    }
}

fn main() -> Result<(), String> {
    let mut input = String::new();
    io::stdin()
        .read_to_string(&mut input)
        .map_err(|e| e.to_string())?;
    let mut lines = input.lines();
    let width = match lines.next() {
        Some("u8") => Width::Byte,
        Some("u64") => Width::Wide,
        _ => return Err("expected u8 or u64".into()),
    };
    let mut tables = Vec::new();
    for (index, line) in lines.enumerate() {
        let row = evaluate_row(line, width, &tables)
            .map_err(|message| format!("row {index}: {message}"))?;
        tables.push(row);
    }
    if tables.is_empty() {
        return Err("missing expression".into());
    }
    for row in tables {
        let values = row.iter().map(u64::to_string).collect::<Vec<_>>();
        println!("{}", values.join(" "));
    }
    Ok(())
}
