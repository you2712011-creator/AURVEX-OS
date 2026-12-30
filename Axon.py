import os
import re

KEYWORDS = {
    'vae',
    'nae',
    'fun',
    'imp',
    'return',
    'if',
    'elif',
    'else',
    'for',
    'in',
    'while',
    'stop',
    'next',
    'true',
    'false',
}

TYPES = {'ny', 'fy', 'ty', 'ray', 'fly', 'my'}

TOKEN_RULES = [
    ('MULTI_COMMENT', r'\$\{[\s\S]*?\};'),
    ('LINE_COMMENT', r'/\$[^\n]*'),
    ('FLOAT', r'\d+\.\d+'),
    ('NUMBER', r'0x[0-9a-fA-F]+|\d+'),
    ('STRING', r'"[^"]*"'),
    ('RANGE', r'\.\.'),
    ('ID', r'[a-zA-Z_]\w*'),
    ('ASSIGN', r'\$'),
    ('ADDR', r'@'),
    ('EQ', r'==|!=|<=|>='),
    ('OP', r'[+\-*/<>]'),
    ('LPAREN', r'\('),
    ('RPAREN', r'\)'),
    ('LBRACE', r'\{'),
    ('RBRACE', r'\}'),
    ('LBRACK', r'\['),
    ('RBRACK', r'\]'),
    ('COMMA', r','),
    ('SEMI', r';'),
    ('SKIP', r'[ \t\n\r]+'),
]

def tokenize(code):
  tokens = []
  pos = 0
  while pos < len(code):
    match = None
    for token_type, pattern in TOKEN_RULES:
      regex = re.compile(pattern)
      match = regex.match(code, pos)
      if match:
        val = match.group(0)
        if token_type not in ('SKIP', 'LINE_COMMENT', 'MULTI_COMMENT'):
          if token_type == 'ID':
            if val in KEYWORDS:
              tokens.append(('KEYWORD', val))
            elif val in TYPES:
              tokens.append(('TYPE', val))
            else:
              tokens.append(('ID', val))
          else:
            tokens.append((token_type, val))
        pos = match.end()
        break
    if not match:
      raise SyntaxError('رمز غير مفهوم عند: ' + code[pos : pos + 10])
  return tokens
class Parser:

  def __init__(self, tokens):
    self.tokens = tokens
    self.pos = 0

  def peek(self):
    return self.tokens[self.pos] if self.pos < len(self.tokens) else None

  def consume(self, expected_type=None, expected_val=None):
    tok = self.peek()
    if not tok:
      raise SyntaxError('نهاية غير متوقعة للكود!')
    if expected_type and tok[0] != expected_type:
      raise SyntaxError('خطأ في الصيغة: ' + str(tok))
    if expected_val and tok[1] != expected_val:
      raise SyntaxError('توقعنا ' + expected_val + ' لكن لقينا ' + tok[1])
    self.pos += 1
    return tok

  def parse_program(self):
    statements = []
    while self.peek():
      statements.append(self.parse_statement())
    return {'type': 'PROGRAM', 'body': statements}

  def parse_statement(self):
    tok = self.peek()

    if tok == ('KEYWORD', 'imp'):
      self.consume('KEYWORD', 'imp')
      lib_name = self.consume('ID')[1]
      self.consume('SEMI')
      return {'type': 'IMPORT', 'lib': lib_name}

    elif tok[0] == 'KEYWORD' and tok[1] in ('vae', 'nae'):
      kind = self.consume('KEYWORD')[1]
      var_type = self.consume('TYPE')[1]
      name = self.consume('ID')[1]
      self.consume('ASSIGN', '$')
      value = self.parse_expression()
      self.consume('SEMI')
      return {
          'type': 'VAR_DECL',
          'kind': kind,
          'var_type': var_type,
          'name': name,
          'value': value,
      }

    elif tok == ('KEYWORD', 'fun'):
      return self.parse_function()

    elif tok == ('KEYWORD', 'return'):
      self.consume('KEYWORD', 'return')
      val = self.parse_expression()
      self.consume('SEMI')
      return {'type': 'RETURN', 'value': val}

    elif tok == ('KEYWORD', 'if'):
      return self.parse_if()

    elif tok == ('KEYWORD', 'while'):
      self.consume('KEYWORD', 'while')
      self.consume('LPAREN')
      cond = self.parse_expression()
      self.consume('RPAREN')
      body = self.parse_block()
      self.consume('SEMI')
      return {'type': 'WHILE', 'condition': cond, 'body': body}

    elif tok == ('KEYWORD', 'for'):
      return self.parse_for()

    elif tok[0] == 'KEYWORD' and tok[1] in ('stop', 'next'):
      ctrl = self.consume('KEYWORD')[1]
      self.consume('SEMI')
      return {'type': 'LOOP_CTRL', 'action': ctrl}

    elif tok == ('OP', '*'):
      self.consume('OP', '*')
      ptr_name = self.consume('ID')[1]
      self.consume('ASSIGN', '$')
      val = self.parse_expression()
      self.consume('SEMI')
      return {'type': 'PTR_WRITE', 'ptr': ptr_name, 'value': val}

    elif tok[0] == 'ID':
      name = self.consume('ID')[1]
      if self.peek() and self.peek()[0] == 'ASSIGN':
        self.consume('ASSIGN', '$')
        val = self.parse_expression()
        self.consume('SEMI')
        return {'type': 'ASSIGN', 'name': name, 'value': val}
      elif self.peek() and self.peek()[0] == 'LPAREN':
        call_node = self.parse_call(name)
        self.consume('SEMI')
        return call_node

    raise SyntaxError('جملة غير مفهومة: ' + str(tok))

  def parse_function(self):
    self.consume('KEYWORD', 'fun')
    name = self.consume('ID')[1]
    self.consume('LPAREN')
    params = []
    while self.peek() and self.peek()[0] != 'RPAREN':
      p_type = self.consume('TYPE')[1]
      p_name = self.consume('ID')[1]
      params.append({'type': p_type, 'name': p_name})
      if self.peek() and self.peek()[0] == 'COMMA':
        self.consume('COMMA')
    self.consume('RPAREN')
    body = self.parse_block()
    self.consume('SEMI')
    return {'type': 'FUNCTION', 'name': name, 'params': params, 'body': body}

  def parse_if(self):
    self.consume('KEYWORD', 'if')
    self.consume('LPAREN')
    cond = self.parse_expression()
    self.consume('RPAREN')
    then_body = self.parse_block()
    elifs = []
    while self.peek() == ('KEYWORD', 'elif'):
      self.consume('KEYWORD', 'elif')
      self.consume('LPAREN')
      e_cond = self.parse_expression()
      self.consume('RPAREN')
      e_body = self.parse_block()
      elifs.append({'condition': e_cond, 'body': e_body})
    else_body = None
    if self.peek() == ('KEYWORD', 'else'):
      self.consume('KEYWORD', 'else')
      else_body = self.parse_block()
    self.consume('SEMI')
    return {
        'type': 'IF',
        'condition': cond,
        'then': then_body,
        'elifs': elifs,
        'else': else_body,
    }

  def parse_for(self):
    self.consume('KEYWORD', 'for')
    self.consume('LPAREN')
    var_name = self.consume('ID')[1]
    self.consume('KEYWORD', 'in')
    start_expr = self.parse_expression()
    if self.peek() and self.peek()[0] == 'RANGE':
      self.consume('RANGE')
      end_expr = self.parse_expression()
      self.consume('RPAREN')
      body = self.parse_block()
      self.consume('SEMI')
      return {
          'type': 'FOR_RANGE',
          'var': var_name,
          'start': start_expr,
          'end': end_expr,
          'body': body,
      }
    else:
      self.consume('RPAREN')
      body = self.parse_block()
      self.consume('SEMI')
      return {
          'type': 'FOR_IN',
          'var': var_name,
          'iterable': start_expr,
          'body': body,
      }

  def parse_block(self):
    self.consume('LBRACE')
    stmts = []
    while self.peek() and self.peek()[0] != 'RBRACE':
      stmts.append(self.parse_statement())
    self.consume('RBRACE')
    return stmts

  def parse_call(self, func_name):
    self.consume('LPAREN')
    args = []
    while self.peek() and self.peek()[0] != 'RPAREN':
      args.append(self.parse_expression())
      if self.peek() and self.peek()[0] == 'COMMA':
        self.consume('COMMA')
    self.consume('RPAREN')
    return {'type': 'CALL', 'name': func_name, 'args': args}

  def parse_expression(self):
    left = self.parse_term()
    while self.peek() and self.peek()[1] in (
        '+',
        '-',
        '>',
        '<',
        '==',
        '!=',
        '<=',
        '>=',
    ):
      op = self.consume()[1]
      right = self.parse_term()
      left = {'type': 'BIN_OP', 'op': op, 'left': left, 'right': right}
    return left

  def parse_term(self):
    left = self.parse_factor()
    while self.peek() and self.peek()[1] in ('*', '/'):
      op = self.consume()[1]
      right = self.parse_factor()
      left = {'type': 'BIN_OP', 'op': op, 'left': left, 'right': right}
    return left

  def parse_factor(self):
    tok = self.peek()
    if not tok:
      raise SyntaxError('نهاية غير متوقعة!')
    if tok == ('OP', '-'):
      self.consume('OP', '-')
      factor = self.parse_factor()
      if factor['type'] == 'NUM':
        factor['val'] = -factor['val']
        return factor
      return {
          'type': 'BIN_OP',
          'op': '-',
          'left': {'type': 'NUM', 'val': 0},
          'right': factor,
      }
    elif tok[0] in ('NUMBER', 'FLOAT'):
      val = self.consume()[1]
      return {
          'type': 'NUM',
          'val': int(val, 0) if tok[0] == 'NUMBER' else float(val),
      }
    elif tok[0] == 'STRING':
      return {'type': 'STR', 'val': self.consume()[1].strip('"')}
    elif tok == ('KEYWORD', 'true') or tok == ('KEYWORD', 'false'):
      return {'type': 'BOOL', 'val': self.consume()[1] == 'true'}
    elif tok[0] == 'LBRACK':
      self.consume('LBRACK')
      items = []
      while self.peek() and self.peek()[0] != 'RBRACK':
        items.append(self.parse_expression())
        if self.peek() and self.peek()[0] == 'COMMA':
          self.consume('COMMA')
      self.consume('RBRACK')
      return {'type': 'LIST', 'items': items}
    elif tok[0] == 'ADDR':
      self.consume('ADDR')
      return {'type': 'ADDR_OF', 'var': self.consume('ID')[1]}
    elif tok == ('OP', '*'):
      self.consume('OP', '*')
      return {'type': 'DEREF', 'ptr': self.consume('ID')[1]}
    elif tok[0] == 'ID':
      name = self.consume('ID')[1]
      if self.peek() and self.peek()[0] == 'LPAREN':
        return self.parse_call(name)
      elif self.peek() and self.peek()[0] == 'LBRACK':
        self.consume('LBRACK')
        idx = self.parse_expression()
        self.consume('RBRACK')
        return {'type': 'INDEX', 'target': name, 'index': idx}
      return {'type': 'VAR', 'name': name}
    elif tok[0] == 'LPAREN':
      self.consume('LPAREN')
      expr = self.parse_expression()
      self.consume('RPAREN')
      return expr
    raise SyntaxError('قيمة غير مفهومة: ' + str(tok))
class ReturnSignal(Exception):

  def __init__(self, value):
    self.value = value

class StopSignal(Exception):
  pass

class NextSignal(Exception):
  pass

class Interpreter:

  def __init__(self):
    self.globals = {}
    self.constants = set()
    self.functions = {}

  def run(self, node, env=None):
    if env is None:
      env = self.globals
    ntype = node['type']

    if ntype == 'PROGRAM':
      for stmt in node['body']:
        self.run(stmt, env)

    elif ntype == 'IMPORT':
      lib_file = node['lib'] + '.ax'
      if not os.path.exists(lib_file):
        raise FileNotFoundError('المكتبة غير موجودة: ' + lib_file)
      with open(lib_file, 'r', encoding='utf-8') as f:
        lib_code = f.read()
      lib_tree = Parser(tokenize(lib_code)).parse_program()
      self.run(lib_tree, self.globals)

    elif ntype == 'VAR_DECL':
      val = self.eval_expr(node['value'], env)
      env[node['name']] = val
      if node['kind'] == 'nae':
        self.constants.add(node['name'])

    elif ntype == 'ASSIGN':
      name = node['name']
      if name in self.constants:
        raise ValueError('لا يمكن تعديل الثابت: ' + name)
      val = self.eval_expr(node['value'], env)
      if name in env:
        env[name] = val
      elif name in self.globals:
        self.globals[name] = val
      else:
        raise NameError('المتغير غير معرّف: ' + name)

    elif ntype == 'FUNCTION':
      self.functions[node['name']] = node

    elif ntype == 'RETURN':
      raise ReturnSignal(self.eval_expr(node['value'], env))

    elif ntype == 'LOOP_CTRL':
      if node['action'] == 'stop':
        raise StopSignal()
      elif node['action'] == 'next':
        raise NextSignal()

    elif ntype == 'IF':
      if self.eval_expr(node['condition'], env):
        for s in node['then']:
          self.run(s, env)
      else:
        executed = False
        for el in node['elifs']:
          if self.eval_expr(el['condition'], env):
            for s in el['body']:
              self.run(s, env)
            executed = True
            break
        if not executed and node['else']:
          for s in node['else']:
            self.run(s, env)

    elif ntype == 'WHILE':
      while self.eval_expr(node['condition'], env):
        try:
          for s in node['body']:
            self.run(s, env)
        except NextSignal:
          continue
        except StopSignal:
          break

    elif ntype == 'FOR_RANGE':
      start = self.eval_expr(node['start'], env)
      end = self.eval_expr(node['end'], env)
      for i in range(start, end):
        env[node['var']] = i
        try:
          for s in node['body']:
            self.run(s, env)
        except NextSignal:
          continue
        except StopSignal:
          break

    elif ntype == 'FOR_IN':
      items = self.eval_expr(node['iterable'], env)
      for item in items:
        env[node['var']] = item
        try:
          for s in node['body']:
            self.run(s, env)
        except NextSignal:
          continue
        except StopSignal:
          break

    elif ntype == 'CALL':
      return self.call_function(node, env)

  def call_function(self, node, env):
    fname = node['name']
    args = [self.eval_expr(arg, env) for arg in node['args']]

    if fname == 'print':
      print(*args)
      return None
    elif fname == 'len':
      return len(args[0])
    elif fname == 'push':
      args[0].append(args[1])
      return None
    elif fname == 'is_digit':
      return str(args[0]).isdigit()
    elif fname == 'is_alpha':
      return str(args[0]).isalpha()
    elif fname == 'ascii':
      return ord(args[0])
    elif fname == 'read_file':
      with open(args[0], 'r', encoding='utf-8') as f:
        return f.read()
    elif fname == 'write_file':
      with open(args[0], 'w', encoding='utf-8') as f:
        f.write(str(args[1]))
      return None
    elif fname == 'write_bytes':
      with open(args[0], 'wb') as f:
        f.write(bytes(args[1]))
      return None

    if fname not in self.functions:
      raise NameError('الدالة غير موجودة: ' + fname)

    func_def = self.functions[fname]
    local_env = {}
    for param, arg_val in zip(func_def['params'], args):
      local_env[param['name']] = arg_val

    try:
      for stmt in func_def['body']:
        self.run(stmt, local_env)
    except ReturnSignal as ret:
      return ret.value
    return None

  def eval_expr(self, node, env):
    ntype = node['type']
    if ntype in ('NUM', 'STR', 'BOOL'):
      return node['val']
    elif ntype == 'LIST':
      return [self.eval_expr(x, env) for x in node['items']]
    elif ntype == 'INDEX':
      target = self.eval_expr({'type': 'VAR', 'name': node['target']}, env)
      idx = self.eval_expr(node['index'], env)
      return target[idx]
    elif ntype == 'VAR':
      name = node['name']
      if name in env:
        return env[name]
      if name in self.globals:
        return self.globals[name]
      raise NameError('المتغير غير معرّف: ' + name)
    elif ntype == 'CALL':
      return self.call_function(node, env)
    elif ntype == 'BIN_OP':
      l = self.eval_expr(node['left'], env)
      r = self.eval_expr(node['right'], env)
      op = node['op']
      if op == '+':
        return l + r
      if op == '-':
        return l - r
      if op == '*':
        return l * r
      if op == '/':
        return l / r
      if op == '>':
        return l > r
      if op == '<':
        return l < r
      if op == '>=':
        return l >= r
      if op == '<=':
        return l <= r
      if op == '==':
        return l == r
      if op == '!=':
        return l != r

def run_axon(filename):
  with open(filename, 'r', encoding='utf-8') as f:
    code = f.read()
  tokens = tokenize(code)
  tree = Parser(tokens).parse_program()
  Interpreter().run(tree)

run_axon('main.ax')
