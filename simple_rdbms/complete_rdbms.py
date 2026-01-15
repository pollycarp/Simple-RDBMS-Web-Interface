# complete_rdbms_fixed.py
"""
COMPLETE RDBMS with all features - FIXED VERSION
"""

import json
import os
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass
from enum import Enum

# ============================================================================
# CORE DATABASE COMPONENTS
# ============================================================================

class SQLParser:
    """Simplified SQL Parser - FIXED VERSION"""
    
    def parse(self, sql: str) -> Dict[str, Any]:
        """Parse SQL into command structure"""
        sql = sql.strip()
        if not sql:
            raise ValueError("Empty SQL")
        
        # Remove trailing semicolon
        if sql.endswith(';'):
            sql = sql[:-1]
        
        sql_upper = sql.upper()
        
        if sql_upper.startswith("CREATE TABLE"):
            return self._parse_create(sql)
        elif sql_upper.startswith("INSERT INTO"):
            return self._parse_insert(sql)
        elif sql_upper.startswith("SELECT"):
            return self._parse_select(sql)
        elif sql_upper.startswith("UPDATE"):
            return self._parse_update(sql)
        elif sql_upper.startswith("DELETE FROM"):
            return self._parse_delete(sql)
        elif sql_upper.startswith("DROP TABLE"):
            return self._parse_drop(sql)
        else:
            raise ValueError(f"Unsupported SQL command: {sql.split()[0]}")
    
    def _parse_create(self, sql: str) -> Dict[str, Any]:
        """Parse CREATE TABLE - FIXED"""
        # Remove CREATE TABLE
        sql = sql[12:].strip()
        
        # Get table name
        paren_idx = sql.find('(')
        if paren_idx == -1:
            raise ValueError("Missing '(' in CREATE TABLE")
        
        table_name = sql[:paren_idx].strip()
        
        # Get column definitions
        cols_part = sql[paren_idx+1:]
        # Find matching closing parenthesis
        open_count = 1
        close_idx = -1
        
        for i, char in enumerate(cols_part):
            if char == '(':
                open_count += 1
            elif char == ')':
                open_count -= 1
                if open_count == 0:
                    close_idx = i
                    break
        
        if close_idx == -1:
            raise ValueError("Missing ')' in CREATE TABLE")
        
        cols_part = cols_part[:close_idx]
        
        # Parse columns
        columns = []
        primary_key = None
        
        for col_def in cols_part.split(','):
            col_def = col_def.strip()
            if not col_def:
                continue
            
            parts = col_def.split()
            if len(parts) < 2:
                raise ValueError(f"Invalid column definition: {col_def}")
            
            col_name = parts[0]
            col_type = parts[1].upper()
            
            # Check constraints
            is_primary = "PRIMARY" in col_def.upper()
            is_unique = "UNIQUE" in col_def.upper() or is_primary
            
            if is_primary:
                if primary_key is not None:
                    raise ValueError("Only one PRIMARY KEY allowed")
                primary_key = col_name
            
            columns.append({
                'name': col_name,
                'type': col_type,
                'primary_key': is_primary,
                'unique': is_unique
            })
        
        return {
            'type': 'create_table',
            'table_name': table_name,
            'columns': columns,
            'primary_key': primary_key
        }
    
    def _parse_insert(self, sql: str) -> Dict[str, Any]:
        """Parse INSERT INTO - FIXED"""
        # Remove INSERT INTO
        sql = sql[11:].strip()
        
        # Get table name
        values_idx = sql.upper().find('VALUES')
        if values_idx == -1:
            raise ValueError("Missing VALUES in INSERT")
        
        table_name = sql[:values_idx].strip()
        
        # Get values part
        values_part = sql[values_idx + 6:].strip()  # "VALUES" is 6 chars
        
        # Find values in parentheses
        if not values_part.startswith('('):
            raise ValueError("Values must start with '('")
        
        # Find matching closing parenthesis
        open_count = 1
        close_idx = -1
        
        for i, char in enumerate(values_part[1:], 1):
            if char == '(':
                open_count += 1
            elif char == ')':
                open_count -= 1
                if open_count == 0:
                    close_idx = i
                    break
        
        if close_idx == -1:
            raise ValueError("Missing closing ')' in VALUES")
        
        values_part = values_part[1:close_idx]  # Remove parentheses
        
        # Parse values
        values = self._parse_values(values_part)
        
        return {
            'type': 'insert',
            'table_name': table_name,
            'values': values
        }
    
    def _parse_values(self, values_str: str) -> List[Any]:
        """Parse comma-separated values"""
        values = []
        current = ''
        in_string = False
        
        for char in values_str:
            if char == "'" and not in_string:
                in_string = True
                current += char
            elif char == "'" and in_string:
                # Check if it's end of string
                in_string = False
                current += char
            elif char == ',' and not in_string:
                values.append(current.strip())
                current = ''
            else:
                current += char
        
        # Add last value
        if current:
            values.append(current.strip())
        
        # Clean values
        cleaned = []
        for val in values:
            val = val.strip()
            if val.startswith("'") and val.endswith("'"):
                cleaned.append(val[1:-1])  # Remove quotes
            elif val.upper() == 'NULL':
                cleaned.append(None)
            elif val.upper() in ('TRUE', 'FALSE'):
                cleaned.append(val.upper() == 'TRUE')
            elif '.' in val:
                try:
                    cleaned.append(float(val))
                except:
                    cleaned.append(val)
            else:
                try:
                    cleaned.append(int(val))
                except:
                    cleaned.append(val)
        
        return cleaned
    
    def _parse_select(self, sql: str) -> Dict[str, Any]:
        """Parse SELECT - FIXED"""
        # Remove SELECT
        sql = sql[6:].strip()
        
        # Get columns
        from_idx = sql.upper().find('FROM')
        if from_idx == -1:
            raise ValueError("Missing FROM in SELECT")
        
        select_part = sql[:from_idx].strip()
        from_part = sql[from_idx + 4:].strip()
        
        # Parse columns
        if select_part == '*':
            columns = ['*']
        else:
            columns = [col.strip() for col in select_part.split(',')]
        
        # Initialize variables
        table_name = from_part
        join_info = None
        where_clause = None
        
        # Check for JOIN
        join_idx = from_part.upper().find('JOIN')
        if join_idx != -1:
            # Simple JOIN parsing
            main_table = from_part[:join_idx].strip()
            join_part = from_part[join_idx + 4:].strip()
            
            # Get JOIN table and ON condition
            on_idx = join_part.upper().find('ON')
            if on_idx == -1:
                raise ValueError("Missing ON in JOIN")
            
            join_table = join_part[:on_idx].strip()
            condition = join_part[on_idx + 2:].strip()
            
            # Check for WHERE after JOIN
            where_idx = condition.upper().find('WHERE')
            if where_idx != -1:
                where_part = condition[where_idx + 5:].strip()
                condition = condition[:where_idx].strip()
                
                # Parse WHERE clause
                if '=' in where_part:
                    left, right = where_part.split('=', 1)
                    where_clause = {
                        'column': left.strip(),
                        'operator': '=',
                        'value': right.strip().strip("'")
                    }
            
            # Parse join condition
            if '=' in condition:
                left, right = condition.split('=', 1)
                join_info = {
                    'type': 'inner',
                    'table': join_table,
                    'condition': {
                        'left': left.strip(),
                        'right': right.strip()
                    }
                }
            
            table_name = main_table
        else:
            # Check for WHERE without JOIN
            where_idx = from_part.upper().find('WHERE')
            if where_idx != -1:
                table_name = from_part[:where_idx].strip()
                where_part = from_part[where_idx + 5:].strip()
                
                if '=' in where_part:
                    left, right = where_part.split('=', 1)
                    where_clause = {
                        'column': left.strip(),
                        'operator': '=',
                        'value': right.strip().strip("'")
                    }
        
        return {
            'type': 'select',
            'columns': columns,
            'table_name': table_name,
            'join': join_info,
            'where': where_clause
        }
    
    def _parse_update(self, sql: str) -> Dict[str, Any]:
        """Parse UPDATE - FIXED"""
        # Remove UPDATE
        sql = sql[6:].strip()
        
        # Get table name
        set_idx = sql.upper().find('SET')
        if set_idx == -1:
            raise ValueError("Missing SET in UPDATE")
        
        table_name = sql[:set_idx].strip()
        
        # Get SET part
        set_part = sql[set_idx + 3:].strip()
        
        # Check for WHERE
        where_idx = set_part.upper().find('WHERE')
        where_part = None
        
        if where_idx != -1:
            where_part = set_part[where_idx + 5:].strip()
            set_part = set_part[:where_idx].strip()
        
        # Parse SET assignments
        updates = {}
        for assignment in set_part.split(','):
            assignment = assignment.strip()
            if '=' in assignment:
                col, val = assignment.split('=', 1)
                col = col.strip()
                val = val.strip()
                
                # Remove quotes if present
                if val.startswith("'") and val.endswith("'"):
                    val = val[1:-1]
                
                # Convert value
                if val.upper() == 'NULL':
                    updates[col] = None
                elif val.upper() in ('TRUE', 'FALSE'):
                    updates[col] = val.upper() == 'TRUE'
                elif '.' in val:
                    try:
                        updates[col] = float(val)
                    except:
                        updates[col] = val
                else:
                    try:
                        updates[col] = int(val)
                    except:
                        updates[col] = val
        
        # Parse WHERE if present
        where_clause = None
        if where_part and '=' in where_part:
            col, val = where_part.split('=', 1)
            col = col.strip()
            val = val.strip()
            
            if val.startswith("'") and val.endswith("'"):
                val = val[1:-1]
            
            where_clause = {
                'column': col,
                'operator': '=',
                'value': val
            }
        
        return {
            'type': 'update',
            'table_name': table_name,
            'updates': updates,
            'where': where_clause
        }
    
    def _parse_delete(self, sql: str) -> Dict[str, Any]:
        """Parse DELETE FROM - FIXED"""
        # Remove DELETE FROM
        sql = sql[11:].strip()
        
        # Get table name
        where_idx = sql.upper().find('WHERE')
        table_name = sql
        where_clause = None
        
        if where_idx != -1:
            table_name = sql[:where_idx].strip()
            where_part = sql[where_idx + 5:].strip()
            
            if '=' in where_part:
                col, val = where_part.split('=', 1)
                col = col.strip()
                val = val.strip()
                
                if val.startswith("'") and val.endswith("'"):
                    val = val[1:-1]
                
                where_clause = {
                    'column': col,
                    'operator': '=',
                    'value': val
                }
        
        return {
            'type': 'delete',
            'table_name': table_name,
            'where': where_clause
        }
    
    def _parse_drop(self, sql: str) -> Dict[str, Any]:
        """Parse DROP TABLE"""
        # Remove DROP TABLE
        sql = sql[10:].strip()
        table_name = sql
        
        return {
            'type': 'drop_table',
            'table_name': table_name
        }

# ============================================================================
# INDEXING
# ============================================================================

class Index:
    """Base index class"""
    
    def __init__(self, column_name: str):
        self.column_name = column_name
        self.index: Dict[Any, Set[int]] = {}
    
    def add(self, value: Any, row_id: int):
        """Add value to index"""
        if value not in self.index:
            self.index[value] = set()
        self.index[value].add(row_id)
    
    def remove(self, value: Any, row_id: int):
        """Remove value from index"""
        if value in self.index:
            self.index[value].discard(row_id)
            if not self.index[value]:
                del self.index[value]
    
    def find(self, value: Any) -> Set[int]:
        """Find row IDs for value"""
        return self.index.get(value, set())
    
    def clear(self):
        """Clear index"""
        self.index.clear()

class PrimaryKeyIndex(Index):
    """Primary key index with uniqueness"""
    
    def add(self, value: Any, row_id: int):
        if value in self.index:
            raise ValueError(f"Duplicate primary key: {value}")
        super().add(value, row_id)

class UniqueIndex(Index):
    """Unique index with uniqueness"""
    
    def add(self, value: Any, row_id: int):
        if value is not None and value in self.index:
            raise ValueError(f"Duplicate unique value: {value}")
        super().add(value, row_id)

# ============================================================================
# TABLE AND DATABASE
# ============================================================================

@dataclass
class ColumnDef:
    """Column definition"""
    name: str
    type: str  # 'INT', 'TEXT', 'FLOAT', 'BOOL'
    primary_key: bool = False
    unique: bool = False

class Row:
    """Table row"""
    
    def __init__(self, values: List[Any], row_id: int):
        self.values = values
        self.row_id = row_id
    
    def __getitem__(self, idx: int):
        return self.values[idx]
    
    def __setitem__(self, idx: int, value: Any):
        self.values[idx] = value

class Table:
    """Database table"""
    
    def __init__(self, name: str, columns: List[ColumnDef]):
        self.name = name
        self.columns = columns
        self.rows: List[Row] = []
        self.next_row_id = 1
        
        # Column index mapping
        self.col_idx = {col.name: i for i, col in enumerate(columns)}
        
        # Indexes
        self.indexes: Dict[str, Index] = {}
        for col in columns:
            if col.primary_key:
                self.indexes[col.name] = PrimaryKeyIndex(col.name)
            elif col.unique:
                self.indexes[col.name] = UniqueIndex(col.name)
        
        # Row ID index
        self.row_id_index = Index("_row_id")
    
    def insert(self, values: List[Any]) -> int:
        """Insert a row"""
        if len(values) != len(self.columns):
            raise ValueError(f"Expected {len(self.columns)} values, got {len(values)}")
        
        # Convert values
        converted = []
        for i, (col, val) in enumerate(zip(self.columns, values)):
            converted.append(self._convert_value(val, col.type))
        
        row_id = self.next_row_id
        row = Row(converted, row_id)
        
        # Check constraints
        self._check_constraints(row, row_id)
        
        # Add to storage
        self.rows.append(row)
        
        # Update indexes
        self._update_indexes(row, row_id, is_insert=True)
        
        self.next_row_id += 1
        return row_id
    
    def _convert_value(self, value: Any, dtype: str) -> Any:
        """Convert value to proper type"""
        if value is None:
            return None
        
        if dtype == 'INT':
            try:
                return int(value)
            except:
                raise ValueError(f"Cannot convert '{value}' to INT")
        elif dtype == 'FLOAT':
            try:
                return float(value)
            except:
                raise ValueError(f"Cannot convert '{value}' to FLOAT")
        elif dtype == 'BOOL':
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                return value.upper() in ('TRUE', '1', 'T', 'YES', 'Y')
            return bool(value)
        elif dtype == 'TEXT':
            return str(value)
        else:
            raise ValueError(f"Unknown type: {dtype}")
    
    def _check_constraints(self, row: Row, row_id: int):
        """Check constraints before insert/update"""
        for i, col in enumerate(self.columns):
            value = row[i]
            
            if col.primary_key and value is None:
                raise ValueError(f"Primary key '{col.name}' cannot be NULL")
            
            if (col.primary_key or col.unique) and value is not None:
                if col.name in self.indexes:
                    existing = self.indexes[col.name].find(value)
                    if existing and not (len(existing) == 1 and next(iter(existing)) == row_id):
                        raise ValueError(f"Duplicate value '{value}' for {'primary key' if col.primary_key else 'unique'} column '{col.name}'")
    
    def _update_indexes(self, row: Row, row_id: int, is_insert: bool = True):
        """Update indexes for a row"""
        self.row_id_index.add(row_id, row_id)
        
        for i, col in enumerate(self.columns):
            if col.name in self.indexes:
                value = row[i]
                if is_insert:
                    self.indexes[col.name].add(value, row_id)
                # For updates, handled separately
    
    def select(self, columns: List[str] = None, where: Dict[str, Any] = None) -> List[Row]:
        """Select rows"""
        if columns is None:
            columns = [col.name for col in self.columns]
        
        result = []
        
        # Use index if available
        if where and where['column'] in self.indexes:
            index = self.indexes[where['column']]
            col_idx = self.col_idx[where['column']]
            target = self._convert_value(where['value'], self.columns[col_idx].type)
            
            row_ids = index.find(target)
            for row in self.rows:
                if row.row_id in row_ids and row[col_idx] == target:
                    result.append(row)
            return result
        
        # Full scan
        for row in self.rows:
            include = True
            
            if where:
                col_idx = self.col_idx[where['column']]
                target = self._convert_value(where['value'], self.columns[col_idx].type)
                if row[col_idx] != target:
                    include = False
            
            if include:
                result.append(row)
        
        return result
    
    def update(self, updates: Dict[str, Any], where: Dict[str, Any] = None) -> int:
        """Update rows"""
        updated = 0
        
        for row in self.rows:
            matches = True
            
            if where:
                col_idx = self.col_idx[where['column']]
                target = self._convert_value(where['value'], self.columns[col_idx].type)
                if row[col_idx] != target:
                    matches = False
            
            if matches:
                # Store old values
                old_values = {}
                for col, new_val in updates.items():
                    col_idx = self.col_idx[col]
                    old_values[col] = row[col_idx]
                
                # Apply updates
                for col, new_val in updates.items():
                    col_idx = self.col_idx[col]
                    row[col_idx] = self._convert_value(new_val, self.columns[col_idx].type)
                
                # Check constraints
                self._check_constraints(row, row.row_id)
                
                # Update indexes
                for col, new_val in updates.items():
                    old_val = old_values[col]
                    if col in self.indexes:
                        self.indexes[col].remove(old_val, row.row_id)
                        self.indexes[col].add(new_val, row.row_id)
                
                updated += 1
        
        return updated
    
    def delete(self, where: Dict[str, Any] = None) -> int:
        """Delete rows"""
        to_delete = []
        
        for row in self.rows:
            matches = True
            
            if where:
                col_idx = self.col_idx[where['column']]
                target = self._convert_value(where['value'], self.columns[col_idx].type)
                if row[col_idx] != target:
                    matches = False
            
            if matches:
                to_delete.append(row)
        
        # Delete rows
        for row in to_delete:
            self.rows.remove(row)
            
            # Remove from indexes
            self.row_id_index.remove(row.row_id, row.row_id)
            for i, col in enumerate(self.columns):
                if col.name in self.indexes:
                    self.indexes[col.name].remove(row[i], row.row_id)
        
        return len(to_delete)
    
    def drop(self):
        """Drop table"""
        self.rows.clear()
        for index in self.indexes.values():
            index.clear()
        self.row_id_index.clear()

class Database:
    """Main database"""
    
    def __init__(self, name: str = "main"):
        self.name = name
        self.tables: Dict[str, Table] = {}
        self.parser = SQLParser()
    
    def execute(self, sql: str) -> Any:
        """Execute SQL command"""
        parsed = self.parser.parse(sql)
        
        if parsed['type'] == 'create_table':
            return self._create_table(parsed)
        elif parsed['type'] == 'insert':
            return self._insert(parsed)
        elif parsed['type'] == 'select':
            return self._select(parsed)
        elif parsed['type'] == 'update':
            return self._update(parsed)
        elif parsed['type'] == 'delete':
            return self._delete(parsed)
        elif parsed['type'] == 'drop_table':
            return self._drop_table(parsed)
        else:
            raise ValueError(f"Unknown command type: {parsed['type']}")
    
    def _create_table(self, parsed: Dict[str, Any]) -> str:
        """Create table"""
        table_name = parsed['table_name']
        
        if table_name in self.tables:
            raise ValueError(f"Table '{table_name}' already exists")
        
        columns = []
        for col_def in parsed['columns']:
            columns.append(ColumnDef(
                name=col_def['name'],
                type=col_def['type'],
                primary_key=col_def['primary_key'],
                unique=col_def['unique']
            ))
        
        self.tables[table_name] = Table(table_name, columns)
        return f"Table '{table_name}' created"
    
    def _insert(self, parsed: Dict[str, Any]) -> str:
        """Insert row"""
        table_name = parsed['table_name']
        
        if table_name not in self.tables:
            raise ValueError(f"Table '{table_name}' does not exist")
        
        table = self.tables[table_name]
        row_id = table.insert(parsed['values'])
        return f"1 row inserted (id: {row_id})"
    
    def _select(self, parsed: Dict[str, Any]) -> List[List[Any]]:
        """Select rows"""
        table_name = parsed['table_name']
        
        if table_name not in self.tables:
            raise ValueError(f"Table '{table_name}' does not exist")
        
        table = self.tables[table_name]
        
        # Handle JOIN
        if parsed.get('join'):
            return self._execute_join(parsed, table)
        
        # Simple SELECT
        rows = table.select(
            columns=parsed['columns'],
            where=parsed.get('where')
        )
        
        # Format results
        result = []
        for row in rows:
            if parsed['columns'] == ['*']:
                result.append(row.values)
            else:
                row_vals = []
                for col in parsed['columns']:
                    col_idx = table.col_idx[col]
                    row_vals.append(row[col_idx])
                result.append(row_vals)
        
        return result
    
    def _execute_join(self, parsed: Dict[str, Any], left_table: Table) -> List[List[Any]]:
        """Execute INNER JOIN using nested loop"""
        join_info = parsed['join']
        right_table_name = join_info['table']
        
        if right_table_name not in self.tables:
            raise ValueError(f"Table '{right_table_name}' does not exist")
        
        right_table = self.tables[right_table_name]
        
        # Parse join condition
        left_cond = join_info['condition']['left']
        right_cond = join_info['condition']['right']
        
        # Extract column names
        if '.' in left_cond:
            _, left_col = left_cond.split('.')
        else:
            left_col = left_cond
        
        if '.' in right_cond:
            _, right_col = right_cond.split('.')
        else:
            right_col = right_cond
        
        # Get column indices
        left_col_idx = left_table.col_idx[left_col]
        right_col_idx = right_table.col_idx[right_col]
        
        # Perform nested loop join
        result = []
        left_rows = left_table.select(where=parsed.get('where'))
        right_rows = right_table.select()
        
        for left_row in left_rows:
            for right_row in right_rows:
                if left_row[left_col_idx] == right_row[right_col_idx]:
                    # Combine rows based on requested columns
                    combined = []
                    for col in parsed['columns']:
                        if col == '*':
                            combined.extend(left_row.values)
                            combined.extend(right_row.values)
                        elif '.' in col:
                            tbl, col_name = col.split('.')
                            if tbl == left_table.name:
                                idx = left_table.col_idx[col_name]
                                combined.append(left_row[idx])
                            elif tbl == right_table.name:
                                idx = right_table.col_idx[col_name]
                                combined.append(right_row[idx])
                        else:
                            # Try left table first
                            if col in left_table.col_idx:
                                idx = left_table.col_idx[col]
                                combined.append(left_row[idx])
                            elif col in right_table.col_idx:
                                idx = right_table.col_idx[col]
                                combined.append(right_row[idx])
                    result.append(combined)
        
        return result
    
    def _update(self, parsed: Dict[str, Any]) -> str:
        """Update rows"""
        table_name = parsed['table_name']
        
        if table_name not in self.tables:
            raise ValueError(f"Table '{table_name}' does not exist")
        
        table = self.tables[table_name]
        updated = table.update(parsed['updates'], parsed.get('where'))
        return f"{updated} row(s) updated"
    
    def _delete(self, parsed: Dict[str, Any]) -> str:
        """Delete rows"""
        table_name = parsed['table_name']
        
        if table_name not in self.tables:
            raise ValueError(f"Table '{table_name}' does not exist")
        
        table = self.tables[table_name]
        deleted = table.delete(parsed.get('where'))
        return f"{deleted} row(s) deleted"
    
    def _drop_table(self, parsed: Dict[str, Any]) -> str:
        """Drop table"""
        table_name = parsed['table_name']
        
        if table_name not in self.tables:
            return f"Table '{table_name}' does not exist"
        
        table = self.tables[table_name]
        table.drop()
        del self.tables[table_name]
        return f"Table '{table_name}' dropped"
    
    def list_tables(self) -> List[str]:
        """List all tables"""
        return list(self.tables.keys())

# ============================================================================
# REPL INTERFACE
# ============================================================================

class REPL:
    """Interactive REPL"""
    
    def __init__(self, db: Database):
        self.db = db
        self.buffer = ""
    
    def run(self):
        """Run the REPL"""
        print("=" * 60)
        print("Simple RDBMS REPL")
        print("Type SQL commands ending with ';'")
        print("Type 'exit' to quit, 'help' for help")
        print("=" * 60)
        
        while True:
            try:
                if self.buffer:
                    prompt = "    -> "
                else:
                    prompt = "simpledb> "
                
                line = input(prompt).strip()
                
                if line.lower() in ('exit', 'quit'):
                    print("Goodbye!")
                    break
                elif line.lower() == 'help':
                    self._print_help()
                    continue
                elif line.lower() == 'tables':
                    tables = self.db.list_tables()
                    if tables:
                        print(f"Tables: {', '.join(tables)}")
                    else:
                        print("No tables")
                    continue
                
                self.buffer += line + " "
                
                if self.buffer.strip().endswith(';'):
                    sql = self.buffer.strip()
                    self.buffer = ""
                    
                    try:
                        result = self.db.execute(sql)
                        self._print_result(result)
                    except Exception as e:
                        print(f"Error: {e}")
            
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except EOFError:
                print("\nGoodbye!")
                break
    
    def _print_help(self):
        """Print help"""
        print("""
Supported SQL:
  CREATE TABLE table (col TYPE [PRIMARY KEY] [UNIQUE], ...)
  INSERT INTO table VALUES (val1, val2, ...)
  SELECT * FROM table [WHERE col = value]
  SELECT col1, col2 FROM table
  SELECT * FROM table1 JOIN table2 ON table1.col = table2.col
  UPDATE table SET col = value [WHERE col = value]
  DELETE FROM table [WHERE col = value]
  DROP TABLE table
  
Commands:
  exit, quit - Exit REPL
  help - Show this help
  tables - List all tables
        """)
    
    def _print_result(self, result):
        """Print query result"""
        if isinstance(result, str):
            print(result)
        elif isinstance(result, list):
            if not result:
                print("No rows returned")
                return
            
            # Format as table
            col_count = len(result[0])
            col_widths = [0] * col_count
            
            for row in result:
                for i, val in enumerate(row):
                    col_widths[i] = max(col_widths[i], len(str(val)))
            
            # Header separator
            separator = "+"
            for width in col_widths:
                separator += "-" * (width + 2) + "+"
            
            print(separator)
            
            # Rows
            for row in result:
                row_str = "|"
                for i, val in enumerate(row):
                    row_str += f" {str(val):<{col_widths[i]}} |"
                print(row_str)
                print(separator)
            
            print(f"{len(result)} row(s) returned")

# ============================================================================
# WEB SERVER
# ============================================================================

def start_web_server(db: Database):
    """Start Flask web server"""
    try:
        from flask import Flask, request, jsonify, render_template_string
    except ImportError:
        print("Flask is not installed. Installing...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "flask"])
        from flask import Flask, request, jsonify, render_template_string
    
    # HTML Template with professional color scheme
    HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Simple RDBMS Web Interface</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
        }
        
        body {
            background-color: #F8FAFC;
            color: #0F172A;
            line-height: 1.6;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        
        header {
            background-color: #0F172A;
            color: white;
            padding: 25px;
            margin-bottom: 30px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        
        h1 {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 10px;
        }
        
        .subtitle {
            color: #94A3B8;
            font-size: 1.1rem;
            margin-bottom: 15px;
        }
        
        .status-bar {
            display: flex;
            gap: 20px;
            margin-top: 15px;
            font-size: 0.9rem;
        }
        
        .status-item {
            background: rgba(255, 255, 255, 0.1);
            padding: 8px 15px;
            border-radius: 20px;
        }
        
        .card {
            background-color: white;
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 25px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
            border: 1px solid #E2E8F0;
        }
        
        .card h2 {
            color: #1E293B;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 3px solid #3B82F6;
            font-size: 1.5rem;
            font-weight: 600;
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        label {
            display: block;
            margin-bottom: 8px;
            color: #475569;
            font-weight: 500;
            font-size: 14px;
        }
        
        textarea, input, select {
            width: 100%;
            padding: 14px;
            border: 2px solid #E2E8F0;
            border-radius: 8px;
            font-size: 15px;
            transition: all 0.3s;
        }
        
        textarea:focus, input:focus, select:focus {
            outline: none;
            border-color: #3B82F6;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
        }
        
        textarea {
            min-height: 150px;
            font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
            font-size: 14px;
            resize: vertical;
            line-height: 1.5;
        }
        
        .btn {
            background-color: #3B82F6;
            color: white;
            border: none;
            padding: 14px 28px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 15px;
            font-weight: 500;
            transition: background-color 0.3s;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            margin-right: 10px;
            margin-bottom: 10px;
        }
        
        .btn:hover {
            background-color: #2563EB;
            transform: translateY(-1px);
        }
        
        .btn:active {
            transform: translateY(0);
        }
        
        .btn-success {
            background-color: #22C55E;
        }
        
        .btn-success:hover {
            background-color: #16A34A;
        }
        
        .btn-danger {
            background-color: #EF4444;
        }
        
        .btn-danger:hover {
            background-color: #DC2626;
        }
        
        .btn-secondary {
            background-color: #64748B;
        }
        
        .btn-secondary:hover {
            background-color: #475569;
        }
        
        .message {
            padding: 15px 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            font-size: 14px;
            animation: fadeIn 0.3s ease-in;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(-10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .message-success {
            background-color: #DCFCE7;
            color: #166534;
            border: 1px solid #BBF7D0;
        }
        
        .message-error {
            background-color: #FEE2E2;
            color: #991B1B;
            border: 1px solid #FECACA;
        }
        
        .message-info {
            background-color: #E0F2FE;
            color: #075985;
            border: 1px solid #BAE6FD;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }
        
        th {
            background-color: #1E293B;
            color: white;
            padding: 16px 20px;
            text-align: left;
            font-weight: 600;
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        td {
            padding: 16px 20px;
            border-bottom: 1px solid #E2E8F0;
            font-size: 14px;
        }
        
        tr:hover {
            background-color: #F8FAFC;
        }
        
        tr:last-child td {
            border-bottom: none;
        }
        
        .tables-list {
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            margin-top: 15px;
        }
        
        .table-badge {
            background-color: #E0F2FE;
            color: #075985;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 13px;
            font-weight: 500;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }
        
        .table-badge::before {
            content: "📊";
        }
        
        .sql-example {
            background-color: #F1F5F9;
            padding: 20px;
            border-radius: 8px;
            margin-top: 20px;
            font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
            font-size: 13px;
            color: #475569;
            border-left: 4px solid #3B82F6;
            line-height: 1.6;
        }
        
        .sql-keyword {
            color: #DC2626;
            font-weight: bold;
        }
        
        .sql-string {
            color: #059669;
        }
        
        .sql-number {
            color: #2563EB;
        }
        
        .loading {
            display: none;
            text-align: center;
            padding: 30px;
            color: #64748B;
        }
        
        .spinner {
            border: 4px solid #F1F5F9;
            border-top: 4px solid #3B82F6;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        footer {
            text-align: center;
            margin-top: 50px;
            padding: 25px;
            color: #64748B;
            font-size: 14px;
            border-top: 1px solid #E2E8F0;
        }
        
        .example-buttons {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 15px;
        }
        
        .example-btn {
            background: #F1F5F9;
            border: 1px solid #E2E8F0;
            color: #475569;
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 13px;
            transition: all 0.2s;
        }
        
        .example-btn:hover {
            background: #E2E8F0;
            color: #0F172A;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Simple RDBMS Web Interface</h1>
            <div class="subtitle">A minimal relational database management system built from scratch</div>
            <div class="status-bar">
                <div class="status-item">Database: {{ db_name }}</div>
                <div class="status-item" id="tableCount">Tables: {{ tables|length }}</div>
                <div class="status-item" id="rowCount">Rows: Loading...</div>
            </div>
        </header>
        
        <div class="card">
            <h2>SQL Command Interface</h2>
            <div class="form-group">
                <label for="sqlCommand">Enter SQL Command:</label>
                <textarea id="sqlCommand" placeholder="Type your SQL command here...">SELECT * FROM users;</textarea>
            </div>
            
            <div class="example-buttons">
                <button class="example-btn" onclick="setSQL('CREATE TABLE users (id INT PRIMARY KEY, name TEXT, email TEXT UNIQUE, age INT);')">
                    Create Users Table
                </button>
                <button class="example-btn" onclick="setSQL('INSERT INTO users VALUES (1, \\'Alice\\', \\'alice@example.com\\', 30);')">
                    Insert Sample User
                </button>
                <button class="example-btn" onclick="setSQL('SELECT * FROM users;')">
                    Select All Users
                </button>
                <button class="example-btn" onclick="setSQL('SELECT users.name, orders.product FROM users JOIN orders ON users.id = orders.user_id;')">
                    Join Example
                </button>
            </div>
            
            <button class="btn" onclick="executeSQL()">
                <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" fill="currentColor" viewBox="0 0 16 16" style="margin-right: 8px;">
                    <path d="M6 12.796V3.204L11.481 8 6 12.796zm.659.753 5.48-4.796a1 1 0 0 0 0-1.506L6.66 2.451C6.011 1.885 5 2.345 5 3.204v9.592a1 1 0 0 0 1.659.753z"/>
                </svg>
                Execute SQL
            </button>
            <button class="btn btn-secondary" onclick="clearSQL()">
                Clear
            </button>
            <button class="btn btn-success" onclick="createSampleData()">
                Create Sample Database
            </button>
            
            <div id="messageArea"></div>
            
            <div class="sql-example">
                <strong>Quick Examples:</strong><br><br>
                <span class="sql-keyword">CREATE TABLE</span> users (<br>
                &nbsp;&nbsp;id <span class="sql-keyword">INT PRIMARY KEY</span>,<br>
                &nbsp;&nbsp;name <span class="sql-keyword">TEXT</span>,<br>
                &nbsp;&nbsp;email <span class="sql-keyword">TEXT UNIQUE</span>,<br>
                &nbsp;&nbsp;age <span class="sql-keyword">INT</span><br>
                );<br><br>
                
                <span class="sql-keyword">INSERT INTO</span> users <span class="sql-keyword">VALUES</span> (<span class="sql-number">1</span>, <span class="sql-string">'Alice'</span>, <span class="sql-string">'alice@example.com'</span>, <span class="sql-number">30</span>);<br><br>
                
                <span class="sql-keyword">SELECT</span> * <span class="sql-keyword">FROM</span> users;<br>
                <span class="sql-keyword">SELECT</span> name, age <span class="sql-keyword">FROM</span> users <span class="sql-keyword">WHERE</span> age > <span class="sql-number">25</span>;<br><br>
                
                <span class="sql-keyword">SELECT</span> users.name, orders.product<br>
                <span class="sql-keyword">FROM</span> users<br>
                <span class="sql-keyword">JOIN</span> orders <span class="sql-keyword">ON</span> users.id = orders.user_id;
            </div>
        </div>
        
        <div class="card">
            <h2>Database Tables</h2>
            <div class="tables-list" id="tablesList">
                {% for table in tables %}
                    <span class="table-badge">{{ table }}</span>
                {% else %}
                    <span style="color: #64748B; font-style: italic;">No tables created yet</span>
                {% endfor %}
            </div>
            <button class="btn btn-secondary" onclick="refreshDatabaseInfo()" style="margin-top: 15px;">
                Refresh Database Info
            </button>
        </div>
        
        <div class="card">
            <h2>Query Results</h2>
            <div class="loading" id="loading">
                <div class="spinner"></div>
                <div>Executing query...</div>
            </div>
            <div id="resultsContainer"></div>
        </div>
        
        <footer>
            <p>Simple RDBMS &copy; 2026 | Educational Database System | Built with Python</p>
            <p style="margin-top: 10px; font-size: 12px; color: #94A3B8;">
                Features: SQL Parser • Indexing • JOIN Operations • Web Interface • In-Memory Storage
            </p>
        </footer>
    </div>
    
    <script>
        function setSQL(sql) {
            document.getElementById('sqlCommand').value = sql;
        }
        
        function clearSQL() {
            document.getElementById('sqlCommand').value = '';
            document.getElementById('messageArea').innerHTML = '';
            document.getElementById('resultsContainer').innerHTML = '';
        }
        
        async function executeSQL() {
            const sql = document.getElementById('sqlCommand').value;
            const messageArea = document.getElementById('messageArea');
            const resultsContainer = document.getElementById('resultsContainer');
            const loading = document.getElementById('loading');
            
            if (!sql.trim()) {
                messageArea.innerHTML = '<div class="message message-error">Please enter an SQL command</div>';
                return;
            }
            
            // Show loading
            loading.style.display = 'block';
            messageArea.innerHTML = '';
            resultsContainer.innerHTML = '';
            
            try {
                const response = await fetch('/api/execute', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ sql: sql })
                });
                
                const data = await response.json();
                
                // Hide loading
                loading.style.display = 'none';
                
                if (data.success) {
                    messageArea.innerHTML = '<div class="message message-success">Query executed successfully!</div>';
                    
                    if (typeof data.result === 'string') {
                        // Simple message result
                        resultsContainer.innerHTML = '<div class="message message-info">' + data.result + '</div>';
                    } else if (Array.isArray(data.result)) {
                        // Table result
                        if (data.result.length === 0) {
                            resultsContainer.innerHTML = '<div class="message message-info">No rows returned</div>';
                        } else {
                            // Create table
                            const rows = data.result;
                            let html = '<table>';
                            
                            // Add headers (use column indices)
                            html += '<thead><tr>';
                            for (let i = 0; i < rows[0].length; i++) {
                                html += '<th>Column ' + (i + 1) + '</th>';
                            }
                            html += '</tr></thead>';
                            
                            // Add rows
                            html += '<tbody>';
                            rows.forEach(row => {
                                html += '<tr>';
                                row.forEach(cell => {
                                    html += '<td>' + (cell === null ? 'NULL' : cell) + '</td>';
                                });
                                html += '</tr>';
                            });
                            html += '</tbody></table>';
                            
                            // Add row count
                            html += '<div style="margin-top: 15px; color: #64748B; font-size: 14px;">';
                            html += rows.length + ' row(s) returned';
                            html += '</div>';
                            
                            resultsContainer.innerHTML = html;
                        }
                    } else {
                        // Other result type
                        resultsContainer.innerHTML = '<div class="message message-info">' + JSON.stringify(data.result, null, 2) + '</div>';
                    }
                } else {
                    // Error
                    messageArea.innerHTML = '<div class="message message-error">Error: ' + data.error + '</div>';
                }
                
                // Refresh database info
                refreshDatabaseInfo();
                
            } catch (error) {
                loading.style.display = 'none';
                messageArea.innerHTML = '<div class="message message-error">Network error: ' + error.message + '</div>';
            }
        }
        
        async function createSampleData() {
            const commands = [
                "CREATE TABLE users (id INT PRIMARY KEY, name TEXT, email TEXT UNIQUE, age INT);",
                "INSERT INTO users VALUES (1, 'Alice Johnson', 'alice@example.com', 30);",
                "INSERT INTO users VALUES (2, 'Bob Smith', 'bob@example.com', 25);",
                "INSERT INTO users VALUES (3, 'Charlie Brown', 'charlie@example.com', 35);",
                "CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, product TEXT, price FLOAT);",
                "INSERT INTO orders VALUES (1, 1, 'Laptop', 999.99);",
                "INSERT INTO orders VALUES (2, 1, 'Wireless Mouse', 49.99);",
                "INSERT INTO orders VALUES (3, 2, 'Mechanical Keyboard', 129.99);",
                "INSERT INTO orders VALUES (4, 3, 'Monitor', 299.99);",
                "INSERT INTO orders VALUES (5, 3, 'Webcam', 89.99);"
            ];
            
            const messageArea = document.getElementById('messageArea');
            const loading = document.getElementById('loading');
            
            loading.style.display = 'block';
            messageArea.innerHTML = '<div class="message message-info">Creating sample database...</div>';
            
            for (let i = 0; i < commands.length; i++) {
                const sql = commands[i];
                try {
                    const response = await fetch('/api/execute', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ sql: sql })
                    });
                    
                    const data = await response.json();
                    if (!data.success) {
                        throw new Error(data.error);
                    }
                    
                    // Update progress
                    const percent = Math.round((i + 1) / commands.length * 100);
                    messageArea.innerHTML = `<div class="message message-info">Creating sample database... ${percent}%</div>`;
                    
                } catch (error) {
                    loading.style.display = 'none';
                    messageArea.innerHTML = '<div class="message message-error">Error: ' + error.message + '</div>';
                    return;
                }
            }
            
            loading.style.display = 'none';
            messageArea.innerHTML = '<div class="message message-success">Sample database created successfully!</div>';
            
            // Set a join example in the SQL box
            document.getElementById('sqlCommand').value = "SELECT users.name, orders.product, orders.price FROM users JOIN orders ON users.id = orders.user_id;";
            
            // Refresh everything
            refreshDatabaseInfo();
        }
        
        async function refreshDatabaseInfo() {
            try {
                // Refresh tables list
                const tablesResponse = await fetch('/api/tables');
                const tablesData = await tablesResponse.json();
                
                if (tablesData.success) {
                    const tablesList = document.getElementById('tablesList');
                    if (tablesData.tables.length > 0) {
                        tablesList.innerHTML = tablesData.tables.map(table => 
                            `<span class="table-badge">${table}</span>`
                        ).join('');
                        document.getElementById('tableCount').textContent = 'Tables: ' + tablesData.tables.length;
                    } else {
                        tablesList.innerHTML = '<span style="color: #64748B; font-style: italic;">No tables created yet</span>';
                        document.getElementById('tableCount').textContent = 'Tables: 0';
                    }
                }
                
                // Get total row count (simplified)
                const countResponse = await fetch('/api/rowcount');
                const countData = await countResponse.json();
                if (countData.success) {
                    document.getElementById('rowCount').textContent = 'Rows: ' + countData.total_rows;
                }
                
            } catch (error) {
                console.error('Failed to refresh database info:', error);
            }
        }
        
        // Initialize on page load
        document.addEventListener('DOMContentLoaded', function() {
            refreshDatabaseInfo();
        });
    </script>
</body>
</html>'''
    
    app = Flask(__name__)
    
    @app.route('/')
    def index():
        """Main page"""
        tables = db.list_tables()
        return render_template_string(HTML_TEMPLATE, tables=tables, db_name=db.name)
    
    @app.route('/api/execute', methods=['POST'])
    def api_execute():
        """Execute SQL API"""
        try:
            data = request.get_json()
            if not data or 'sql' not in data:
                return jsonify({'success': False, 'error': 'No SQL provided'})
            
            result = db.execute(data['sql'])
            return jsonify({'success': True, 'result': result})
        
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    @app.route('/api/tables', methods=['GET'])
    def api_tables():
        """Get tables list"""
        try:
            tables = db.list_tables()
            return jsonify({'success': True, 'tables': tables})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    @app.route('/api/rowcount', methods=['GET'])
    def api_rowcount():
        """Get total row count"""
        try:
            total_rows = 0
            for table_name in db.list_tables():
                table = db.tables[table_name]
                total_rows += len(table.rows)
            return jsonify({'success': True, 'total_rows': total_rows})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    print("\n" + "=" * 60)
    print("Starting Simple RDBMS Web Server")
    print("Server running at: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

# ============================================================================
# MAIN APPLICATION
# ============================================================================

def run_tests():
    """Run comprehensive tests"""
    print("=" * 60)
    print("Running RDBMS Tests")
    print("=" * 60)
    
    db = Database()
    
    tests = [
        ("CREATE TABLE users (id INT PRIMARY KEY, name TEXT, age INT)", 
         "Create users table"),
        
        ("INSERT INTO users VALUES (1, 'Alice', 30)",
         "Insert Alice"),
        
        ("INSERT INTO users VALUES (2, 'Bob', 25)",
         "Insert Bob"),
        
        ("INSERT INTO users VALUES (3, 'Charlie', 35)",
         "Insert Charlie"),
        
        ("SELECT * FROM users",
         "Select all users"),
        
        ("SELECT name, age FROM users WHERE age > 30",
         "Select users older than 30"),
        
        ("UPDATE users SET age = 31 WHERE id = 1",
         "Update Alice's age"),
        
        ("DELETE FROM users WHERE id = 3",
         "Delete Charlie"),
        
        ("CREATE TABLE orders (id INT PRIMARY KEY, user_id INT, product TEXT, price FLOAT)",
         "Create orders table"),
        
        ("INSERT INTO orders VALUES (1, 1, 'Laptop', 999.99)",
         "Insert order 1"),
        
        ("INSERT INTO orders VALUES (2, 2, 'Mouse', 49.99)",
         "Insert order 2"),
        
        ("SELECT users.name, orders.product, orders.price FROM users JOIN orders ON users.id = orders.user_id",
         "Join users and orders"),
        
        ("DROP TABLE orders",
         "Drop orders table"),
    ]
    
    for sql, description in tests:
        print(f"\n{description}:")
        print(f"  SQL: {sql};")
        try:
            result = db.execute(sql + ";")
            if isinstance(result, str):
                print(f"  Result: {result}")
            elif isinstance(result, list):
                if result:
                    print(f"  Result: {len(result)} row(s)")
                    for row in result[:3]:  # Show first 3 rows
                        print(f"    {row}")
                    if len(result) > 3:
                        print(f"    ... and {len(result) - 3} more")
                else:
                    print("  Result: No rows")
        except Exception as e:
            print(f"  Error: {e}")
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)

def main():
    """Main entry point"""
    import sys
    
    db = Database()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--test':
            run_tests()
        elif sys.argv[1] == '--repl':
            repl = REPL(db)
            repl.run()
        elif sys.argv[1] == '--web':
            start_web_server(db)
        else:
            print("Usage:")
            print("  python complete_rdbms_fixed.py --test    # Run tests")
            print("  python complete_rdbms_fixed.py --repl    # Start REPL")
            print("  python complete_rdbms_fixed.py --web     # Start web server")
    else:
        # Interactive menu
        print("=" * 60)
        print("Simple RDBMS - Complete Database System")
        print("=" * 60)
        print("\nChoose mode:")
        print("1. Run comprehensive tests")
        print("2. Start interactive REPL")
        print("3. Start web interface (requires Flask)")
        print("4. Exit")
        
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == '1':
            run_tests()
        elif choice == '2':
            repl = REPL(db)
            repl.run()
        elif choice == '3':
            start_web_server(db)
        else:
            print("Goodbye!")

if __name__ == "__main__":
    main()