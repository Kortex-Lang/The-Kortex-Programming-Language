import os
import subprocess
import sys

# ==========================================
# PHASE 1: THE LEXER
# ==========================================
class Token:
    def __init__(self, type_str, value):
        self.type = type_str
        self.value = value
    def __repr__(self):
        return f"{self.type}({self.value})"

def lexer(source_code):
    tokens = []
    i = 0
    while i < len(source_code):
        char = source_code[i]
        if char.isspace():
            i += 1
            continue
        if char == '#':
            # Keep reading until the end of text OR a newline (\n) occurs
            while i < len(source_code) and source_code[i] != '\n':
                i += 1
            continue
        if char == '"':
            i += 1 
            text = ""

            while i < len(source_code) and source_code[i] != '"':
                text += source_code[i]
                i += 1
            tokens.append(Token("STRING", text))
            i += 1 
            continue
        # ------------------------------------
        if char == '=':
            tokens.append(Token("EQUAL", char))
            i += 1
            continue
        elif char == '+':
            tokens.append(Token("PLUS", char))
            i += 1
            continue
        elif char == '-':
            tokens.append(Token("MINUS", char))
            i += 1
            continue
        elif char == '*':
            tokens.append(Token("MULTIPLY", char))
            i += 1
            continue
        elif char == ':' or char == "/":
            tokens.append(Token("DIVIDE", char))
            i += 1
            continue
        elif char == '[':
            tokens.append(Token("BRACKET_OPEN", char))
            i += 1
            continue
        elif char == ']':
            tokens.append(Token("BRACKET_CLOSE", char))
            i += 1
            continue
        elif char == '(':
            tokens.append(Token("PAREN_OPEN", char))
            i += 1
            continue
        elif char == ')':
            tokens.append(Token("PAREN_CLOSE", char))
            i += 1
            continue
        elif char == ',':
            tokens.append(Token("COMMA", char))
            i += 1
            continue
        elif char == '@':
            tokens.append(Token("MATMUL", char))
            i += 1
            continue
        elif char == '<':
            tokens.append(Token("LESS", char))
            i += 1
            continue
        elif char == '>':
            tokens.append(Token("GREATER", char))
            i += 1
            continue
        elif char == '{':
            tokens.append(Token("BRACE_OPEN", char))
            i += 1
            continue
        elif char == '}':
            tokens.append(Token("BRACE_CLOSE", char))
            i += 1
            continue
        if char.isdigit():
            number_as_text = ""
            # Keep reading as long as it is a digit OR a dot
            while i < len(source_code) and (source_code[i].isdigit() or source_code[i] == '.'):
                number_as_text += source_code[i]
                i += 1
            # If a dot is present, it's a float, otherwise integer
            if '.' in number_as_text:
                tokens.append(Token("NUMBER", float(number_as_text)))
            else:
                tokens.append(Token("NUMBER", int(number_as_text)))
            continue
        if char.isalpha():
            name = ""
            # Keep reading as long as it's letters, digits OR underscores!
            while i < len(source_code) and (source_code[i].isalnum() or source_code[i] == '_'):
                name += source_code[i]
                i += 1
                
            # --- NEW: Filter logic words! ---
            if name == "and":
                tokens.append(Token("AND", name))
            elif name == "or":
                tokens.append(Token("OR", name))
            else:
                tokens.append(Token("NAME", name))
            # ----------------------------------
            continue
        print(f"Error: Unknown character '{char}'")
        break
    return tokens

# ==========================================
# PHASE 2: THE SMART PARSER (Tree-Builder)
# ==========================================
class ProgramNode:
    def __init__(self, lines):
        self.lines = lines

class NumberNode:
    def __init__(self, token):
        self.token = token
        self.value = token.value
    def __repr__(self):
        return f"{self.value}"
    
class StringNode:
    def __init__(self, token):
        self.token = token
        self.value = token.value
    def __repr__(self):
        return f'TEXT("{self.value}")'

class MathNode:
    def __init__(self, left, operator_token, right):
        self.left = left
        self.operator_token = operator_token
        self.right = right
    def __repr__(self):
        return f"({self.left} {self.operator_token.value} {self.right})"

class VariableAccessNode:
    def __init__(self, name_token):
        self.name_token = name_token
    def __repr__(self):
        return f"READ({self.name_token.value})"

class FunctionCallNode:
    def __init__(self, name_token, arguments):
        self.name_token = name_token
        self.arguments = arguments # List of arguments within the parentheses
    def __repr__(self):
        return f"CALL({self.name_token.value}, {self.arguments})"

class AssignmentNode:
    def __init__(self, name_token, value_node):
        self.name_token = name_token
        self.value_node = value_node 
    def __repr__(self):
        return f"SAVE({self.name_token.value} = {self.value_node})"

class LoopNode:
    def __init__(self, count_node, lines):
        self.count_node = count_node 
        self.lines = lines           
    def __repr__(self):
        return f"LOOP({self.count_node} times, {self.lines})"

class WhileNode:
    def __init__(self, condition, lines):
        self.condition = condition
        self.lines = lines
    def __repr__(self):
        return f"WHILE({self.condition}) DO({self.lines})"

class IfNode:
    def __init__(self, condition, if_lines, else_lines):
        self.condition = condition
        self.if_lines = if_lines
        self.else_lines = else_lines 
    def __repr__(self):
        return f"IF({self.condition}) THEN({self.if_lines}) ELSE({self.else_lines})"

class TensorNode:
    def __init__(self, elements):
        self.elements = elements 
    def __repr__(self):
        return f"TENSOR({self.elements})"

class TensorCreateNode:
    def __init__(self, size_node):
        self.size_node = size_node
    def __repr__(self):
        return f"TENSOR_NEW({self.size_node})"

class ArrayAccessNode:
    def __init__(self, name_token, index_node):
        self.name_token = name_token
        self.index_node = index_node
    def __repr__(self):
        return f"ARRAY_READ({self.name_token.value}[{self.index_node}])"

class ArrayAssignmentNode:
    def __init__(self, name_token, index_node, value_node):
        self.name_token = name_token
        self.index_node = index_node
        self.value_node = value_node
    def __repr__(self):
        return f"ARRAY_WRITE({self.name_token.value}[{self.index_node}] = {self.value_node})"

class FunctionDefNode:
    def __init__(self, name_token, parameter_tokens, lines):
        self.name_token = name_token
        self.parameter_tokens = parameter_tokens 
        self.lines = lines 
    def __repr__(self):
        return f"FUNCTION_DEF({self.name_token.value}, {self.parameter_tokens})"

class ReturnNode:
    def __init__(self, value_node):
        self.value_node = value_node
    def __repr__(self):
        return f"RETURN({self.value_node})"

class CHeaderNode:
    def __init__(self, filename):
        self.filename = filename

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = -1
        self.current_token = None
        self.forward()

    def forward(self):
        self.pos += 1
        if self.pos < len(self.tokens):
            self.current_token = self.tokens[self.pos]
        else:
            self.current_token = None

    def factor(self):
        token = self.current_token
        if token == None:
            return None

        # We trick the computer: We turn "-0.3" internally simply into "0 - 0.3"
        if token.type == "MINUS":
            self.forward() 
            zero_node = NumberNode(Token("NUMBER", 0.0)) 
            right = self.factor() 
            return MathNode(zero_node, token, right)
            
        # 1. Number
        if token.type == "NUMBER":
            self.forward()
            return NumberNode(token)
        
        # 2. Text (String)
        elif token.type == "STRING":
            self.forward()
            return StringNode(token)
            
        # 3. Variable, Function OR Array-Access?
        elif token.type == "NAME":
            
            # Case A: It is a function call -> name()
            if self.pos + 1 < len(self.tokens) and self.tokens[self.pos+1].type == "PAREN_OPEN":
                name_token = token
                self.forward() 
                self.forward() 
                
                arguments = []
                # Handle empty brackets, e.g. random()
                if self.current_token != None and self.current_token.type != "PAREN_CLOSE":
                    arguments.append(self.expression())
                    while self.current_token != None and self.current_token.type == "COMMA":
                        self.forward() 
                        arguments.append(self.expression())

                if self.current_token != None and self.current_token.type == "PAREN_CLOSE":
                    self.forward() 

                if name_token.value == "tensor":
                    if len(arguments) != 1:
                        raise ValueError("Error: tensor(size) needs exactly 1 number in brackets!")
                    return TensorCreateNode(arguments[0])
                return FunctionCallNode(name_token, arguments)
                
            # Case B: It is an array access -> name[x]
            elif self.pos + 1 < len(self.tokens) and self.tokens[self.pos+1].type == "BRACKET_OPEN":
                name_token = token
                self.forward() 
                self.forward() 
                index_node = self.expression() 
                if self.current_token != None and self.current_token.type == "BRACKET_CLOSE":
                    self.forward() 
                return ArrayAccessNode(name_token, index_node)
                
            # Case C: It is just a normal variable -> name
            else:
                self.forward()
                return VariableAccessNode(token)
                
        # 4. Normal Math Brackets (e.g. (5 + 3) * 2 )
        elif token.type == "PAREN_OPEN":
            self.forward() 
            math_content = self.expression()
            if self.current_token != None and self.current_token.type == "PAREN_CLOSE":
                self.forward() 
            return math_content
            
        # 5. BUILD TENSOR LITERALS (e.g. [1.0, 2.0, 3.0])
        elif token.type == "BRACKET_OPEN":
            self.forward() 
            elements = []
            
            # If the bracket doesn't close immediately, read numbers!
            if self.current_token != None and self.current_token.type != "BRACKET_CLOSE":
                elements.append(self.expression())

                while self.current_token != None and self.current_token.type == "COMMA":
                    self.forward() 
                    elements.append(self.expression())
                    
            if self.current_token != None and self.current_token.type == "BRACKET_CLOSE":
                self.forward()
                
            return TensorNode(elements)

    def statement(self):
        if self.current_token.type == "NAME":
            name_text = self.current_token.value

            if name_text == "return":
                self.forward() 
                value = self.expression() 
                return ReturnNode(value)

            if name_text == "function":
                self.forward() 
                function_name_token = self.current_token
                self.forward() 
                
                self.forward() 
                parameters = []

                if self.current_token != None and self.current_token.type != "PAREN_CLOSE":
                    parameters.append(self.current_token)
                    self.forward()
                    while self.current_token != None and self.current_token.type == "COMMA":
                        self.forward() 
                        parameters.append(self.current_token)
                        self.forward() 
                
                self.forward() 
                self.forward() 

                lines = []
                while self.current_token != None and self.current_token.type != "BRACE_CLOSE":
                    lines.append(self.statement())
                
                self.forward() 
                return FunctionDefNode(function_name_token, parameters, lines)

            if name_text == "repeat":
                self.forward() 
                count = self.expression() 
                
                if self.current_token != None and self.current_token.type == "BRACE_OPEN":
                    self.forward() 
                    
                lines_in_block = []

                while self.current_token != None and self.current_token.type != "BRACE_CLOSE":
                    lines_in_block.append(self.statement())

                if self.current_token != None and self.current_token.type == "BRACE_CLOSE":
                    self.forward() 
                    
                return LoopNode(count, lines_in_block)

            if self.pos + 1 < len(self.tokens) and self.tokens[self.pos+1].type == "EQUAL":
                name_token = self.current_token
                self.forward() 
                self.forward() 
                value_node = self.expression()
                return AssignmentNode(name_token, value_node)
            
            elif self.pos + 1 < len(self.tokens) and self.tokens[self.pos+1].type == "BRACKET_OPEN":
                # Since it's complicated to predict if an "=" follows,
                # we make a "Savepoint". If it's something else, we jump back.
                saved_pos = self.pos 
                
                name_token = self.current_token
                self.forward() 
                self.forward() 
                index_node = self.expression() 
                
                if self.current_token != None and self.current_token.type == "BRACKET_CLOSE":
                    self.forward() 
                    
                    if self.current_token != None and self.current_token.type == "EQUAL":
                        self.forward()
                        value_node = self.expression()
                        return ArrayAssignmentNode(name_token, index_node, value_node)

                self.pos = saved_pos
                self.current_token = self.tokens[self.pos]

            if name_text == "if":
                self.forward()
                condition = self.expression() 

                if_lines = []
                if self.current_token != None and self.current_token.type == "BRACE_OPEN":
                    self.forward() 
                    while self.current_token != None and self.current_token.type != "BRACE_CLOSE":
                        if_lines.append(self.statement())

                    if self.current_token != None and self.current_token.type == "BRACE_CLOSE":
                        self.forward() 

                else_lines = None

                if self.current_token != None and self.current_token.type == "NAME" and self.current_token.value == "else":
                    self.forward() 
                    else_lines = []
                    
                    if self.current_token != None and self.current_token.type == "BRACE_OPEN":
                        self.forward() 
                        while self.current_token != None and self.current_token.type != "BRACE_CLOSE":
                            else_lines.append(self.statement())
                        
                        if self.current_token != None and self.current_token.type == "BRACE_CLOSE":
                            self.forward() 
                            
                return IfNode(condition, if_lines, else_lines)
            
            if name_text == "while":
                self.forward() 
                condition = self.expression() 
                
                if self.current_token != None and self.current_token.type == "BRACE_OPEN":
                    self.forward()
                    
                lines_in_block = []
                while self.current_token != None and self.current_token.type != "BRACE_CLOSE":
                    lines_in_block.append(self.statement())
                    
                if self.current_token != None and self.current_token.type == "BRACE_CLOSE":
                    self.forward() 
                    
                return WhileNode(condition, lines_in_block)
            # --------------------------------------------
        
        # If it's not a keyword and not an assignment, it's just math
        return self.expression()
            
    def term(self):
        left = self.factor()
        while self.current_token != None and self.current_token.type in ("MULTIPLY", "DIVIDE", "MATMUL"):
            operator_token = self.current_token
            self.forward()
            right = self.factor()
            left = MathNode(left, operator_token, right)
        return left

    def math_expression(self):
        left = self.term()
        while self.current_token != None and self.current_token.type in ("PLUS", "MINUS"):
            operator_token = self.current_token
            self.forward()
            right = self.term()
            left = MathNode(left, operator_token, right)
        return left

    def comparison_expression(self):
        left = self.math_expression()
        while self.current_token != None and self.current_token.type in ("LESS", "GREATER"):
            operator_token = self.current_token
            self.forward()
            right = self.math_expression()
            left = MathNode(left, operator_token, right)
        return left

    def expression(self):
        left = self.comparison_expression()
        while self.current_token != None and self.current_token.type in ("AND", "OR"):
            operator_token = self.current_token
            self.forward()
            right = self.comparison_expression() 
            left = MathNode(left, operator_token, right)
        return left
    
    def program(self):
        lines = []
        while self.current_token != None:
            # --- THE LIBRARIES (IMPORTS) ---
            if self.current_token.type == "NAME" and self.current_token.value == "import":
                self.forward() 
                
                if self.current_token.type != "STRING":
                    raise ValueError("After 'import' a text with quotes must follow!")
                path = self.current_token.value
                self.forward() 
                # Case A: It's a Kortex library
                if path.endswith(".k"):
                    if not os.path.exists(path):            
                        kpkg_path = os.path.join(os.path.expanduser("~"), ".kortex", "packages", path)
                        if os.path.exists(kpkg_path):
                            path = kpkg_path
                        else:
                            raise FileNotFoundError(f"Kortex library '{path}' was not found locally OR in kpkg (~/.kortex/packages/)!")
                        # ---------------------------------
                        
                    with open(path, "r", encoding="utf-8") as f:
                        sub_code = f.read()
                    # run Lexer and Parser on the other file
                    sub_ast = Parser(lexer(sub_code)).program()
                    lines.extend(sub_ast.lines)

                else:
                    lines.append(CHeaderNode(path))
            # -----------------------------------
            else:
                lines.append(self.statement())
                
        return ProgramNode(lines)

# ==========================================
# PHASE 4: THE KORTEX-COMPILER (C-Generator)
# ==========================================
GLOBAL_FUNCS = {}
GENERATED_C_FUNCS = ""
COMPILED_VARIANTS = set()

def _meta_scalar():
    return {"type": "scalar"}

def _meta_string():
    return {"type": "string"}

def _meta_is_string(meta):
    return meta is not None and meta.get("type") == "string"

def _meta_tensor(size):
    return {"type": "tensor", "size": size}

def _meta_is_scalar(meta):
    return meta is not None and meta.get("type") == "scalar"

def _meta_is_tensor(meta):
    return meta is not None and meta.get("type") == "tensor"

def _meta_size(meta):
    if not _meta_is_tensor(meta):
        return None
    return meta.get("size")

def _meta_format(meta):
    if meta is None:
        return "unknown"
    if _meta_is_scalar(meta):
        return "Scalar"
    if _meta_is_tensor(meta):
        return f"Tensor[{_meta_size(meta)}]"
    if _meta_is_string(meta):
        return "String"
    return str(meta)

def _get_meta(variable_info, name):
    meta = variable_info.get(name)
    if isinstance(meta, int):
        meta = _meta_tensor(meta)
        variable_info[name] = meta
    return meta

def _expect_scalar(meta, context):
    if not _meta_is_scalar(meta):
        raise ValueError(f"Type error in {context}: expected Scalar, got {_meta_format(meta)}")

def _expect_tensor(meta, context):
    if not _meta_is_tensor(meta):
        raise ValueError(f"Type error in {context}: expected Tensor, got {_meta_format(meta)}")

def _number_as_int_if_possible(node):
    if not isinstance(node, NumberNode):
        return None
    value = node.value
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None

def compile_expression(node, variable_info):
    if isinstance(node, NumberNode):
        return str(node.value), _meta_scalar()
    
    # Transform new text code into pure C-String
    if isinstance(node, StringNode):
        return f'"{node.value}"', _meta_string()

    if isinstance(node, VariableAccessNode):
        name = node.name_token.value
        meta = _get_meta(variable_info, name)
        if meta is None:
            raise ValueError(f"Type error: Variable '{name}' was not defined before use")
        return name, meta
    
    # Generate Array Read-Access
    if isinstance(node, ArrayAccessNode):
        name = node.name_token.value
        meta = _get_meta(variable_info, name)
        _expect_tensor(meta, f"Array Read-Access '{name}'") # Only allowed for Tensors!
        
        idx_code, idx_meta = compile_expression(node.index_node, variable_info)
        _expect_scalar(idx_meta, "Array index must be a number")
        
        # KORTEX MAGIC: We cut off decimals in C by forcing "(int)"!
        return f"{name}[(int)({idx_code})]", _meta_scalar()

    if isinstance(node, MathNode):
        left_code, left_meta = compile_expression(node.left, variable_info)
        right_code, right_meta = compile_expression(node.right, variable_info)
        op = node.operator_token.type

        if op == "MATMUL":
            _expect_tensor(left_meta, "Operator '@' (left)")
            _expect_tensor(right_meta, "Operator '@' (right)")
            size_left = _meta_size(left_meta)
            size_right = _meta_size(right_meta)
            if size_left != size_right:
                raise ValueError(f"Shape error at '@': Tensor[{size_left}] vs Tensor[{size_right}]")
            return f"dot({left_code}, {right_code}, {size_left})", _meta_scalar()

        if _meta_is_tensor(left_meta) or _meta_is_tensor(right_meta):
            raise ValueError(
                f"Type error: Operator '{node.operator_token.value}' only supports Scalars; "
                "for Tensors use e.g. add/sub/scale"
            )

        op_map = {
            "PLUS": "+", "MINUS": "-", "MULTIPLY": "*", "DIVIDE": "/", 
            "LESS": "<", "GREATER": ">", 
            "AND": "&&", "OR": "||"
        }
        symbol = op_map.get(op)
        if symbol is None:
            raise ValueError(f"Internal Error: Unknown math operator '{op}'")
        return f"({left_code} {symbol} {right_code})", _meta_scalar()

    if isinstance(node, FunctionCallNode):
        return compile_function_call(node, variable_info)

    raise ValueError(f"Type error: Unexpected expression type {type(node).__name__}")

def compile_function_call(node, variable_info):
    name = node.name_token.value
    arg_infos = [compile_expression(arg, variable_info) for arg in node.arguments]
    arguments = [code for code, _ in arg_infos]
    meta = [m for _, m in arg_infos]

    if name == "random":
        if len(arguments) != 0:
            raise ValueError("random() expects no arguments")
        return "k_random()", _meta_scalar()
    
    if name == "read":
        if len(arguments) != 0: raise ValueError("read() expects no arguments")
        c_code = "({static char __b[256]; scanf(\" %255[^\\n]\", __b); int __c; while((__c = getchar()) != '\\n' && __c != EOF){} __b;})"
        return c_code, _meta_string()

    if name == "read_number":
        if len(arguments) != 0: raise ValueError("read_number() expects no arguments")
        # If the user types text, the buffer is cleaned up and it returns 0.0!
        c_code = "({float __t = 0.0f; if(scanf(\"%f\", &__t) != 1) { int __c; while((__c = getchar()) != '\\n' && __c != EOF){} } __t;})"
        return c_code, _meta_scalar()

    # 3. The Conversion-Tool (Turns Text into Math-Number)
    if name == "to_number":
        if len(arguments) != 1: raise ValueError("to_number(text) expects exactly 1 argument")
        if not _meta_is_string(meta[0]):
            raise ValueError("Type error: to_number() only works with text (Strings)!")
        # Uses the native C-Command atof (ASCII to Float) from <stdlib.h>
        return f"((float)atof({arguments[0]}))", _meta_scalar()
    # ---------------------------------------------------------
    # --------------------------

    if name == "print":
        # If no arguments inside: Just an empty line!
        if len(arguments) == 0:
            return 'printf("\\n");\n', None
            
        c_code = ""
        # We process ALL arguments (separated by comma) in the print-brackets!
        for i in range(len(arguments)):
            arg_code = arguments[i]
            arg_meta = meta[i]
            
            # Text (String)
            if _meta_is_string(arg_meta):
                c_code += f'printf("%s", {arg_code}); '
                
            # Single Number (Scalar)
            elif _meta_is_scalar(arg_meta):
                c_code += f'printf("%g", {arg_code}); '
                
            # Tensor / Matrix
            elif _meta_is_tensor(arg_meta):
                size = _meta_size(arg_meta)
                c_code += f'printf("["); '
                c_code += f'for(int __i=0; __i<{size}; __i++) {{ '
                c_code += f'printf("%g", {arg_code}[__i]); '
                c_code += f'if(__i < {size}-1) printf(", "); '
                c_code += f'}} printf("]"); '
                
            else:
                raise ValueError(f"Type error: print does not support this format: {_meta_format(arg_meta)}")
        
        # At the end of print() we ALWAYS automatically make a line break!
        c_code += 'printf("\\n");\n'
        return c_code, None

    if name == "relu":
        if len(arguments) != 1:
            raise ValueError("relu(x) expects exactly 1 argument")
        _expect_scalar(meta[0], "relu(x)")
        return f"({arguments[0]} > 0.0 ? {arguments[0]} : 0.0)", _meta_scalar()

    if name == "sigmoid":
        if len(arguments) != 1:
            raise ValueError("sigmoid(x) expects exactly 1 argument")
        _expect_scalar(meta[0], "sigmoid(x)")
        return f"(1.0f / (1.0f + expf(-({arguments[0]}))))", _meta_scalar()

    if name == "mse":
        if len(arguments) != 3:
            raise ValueError("mse(pred, target, size) expects exactly 3 arguments")
        _expect_tensor(meta[0], "mse(pred, target, size) pred")
        _expect_tensor(meta[1], "mse(pred, target, size) target")
        _expect_scalar(meta[2], "mse(pred, target, size) size")
        if _meta_size(meta[0]) != _meta_size(meta[1]):
            raise ValueError(
                f"Shape error in mse: pred={_meta_format(meta[0])}, target={_meta_format(meta[1])}"
            )
        return f"mse({arguments[0]}, {arguments[1]}, {arguments[2]})", _meta_scalar()

    if name == "matmul":
        if len(arguments) != 6:
            raise ValueError("matmul(a, b, out, rows_a, cols_a, cols_b) expects exactly 6 arguments")
        _expect_tensor(meta[0], "matmul a")
        _expect_tensor(meta[1], "matmul b")
        _expect_tensor(meta[2], "matmul out")
        _expect_scalar(meta[3], "matmul rows_a")
        _expect_scalar(meta[4], "matmul cols_a")
        _expect_scalar(meta[5], "matmul cols_b")

        rows = _number_as_int_if_possible(node.arguments[3])
        cols_a = _number_as_int_if_possible(node.arguments[4])
        cols_b = _number_as_int_if_possible(node.arguments[5])
        if rows is not None and cols_a is not None and cols_b is not None:
            size_a = _meta_size(meta[0])
            size_b = _meta_size(meta[1])
            size_out = _meta_size(meta[2])
            if size_a != rows * cols_a:
                raise ValueError(f"Shape error in matmul: a has {size_a}, expects {rows * cols_a}")
            if size_b != cols_a * cols_b:
                raise ValueError(f"Shape error in matmul: b has {size_b}, expects {cols_a * cols_b}")
            if size_out != rows * cols_b:
                raise ValueError(f"Shape error in matmul: out has {size_out}, expects {rows * cols_b}")
        return (
            f"matmul({arguments[0]}, {arguments[1]}, {arguments[2]}, "
            f"{arguments[3]}, {arguments[4]}, {arguments[5]});\n",
            None,
        )

    if name == "sub":
        if len(arguments) != 4:
            raise ValueError("sub(a, b, out, size) expects exactly 4 arguments")
        _expect_tensor(meta[0], "sub a")
        _expect_tensor(meta[1], "sub b")
        _expect_tensor(meta[2], "sub out")
        _expect_scalar(meta[3], "sub size")
        s0, s1, s2 = _meta_size(meta[0]), _meta_size(meta[1]), _meta_size(meta[2])
        if not (s0 == s1 == s2):
            raise ValueError(f"Shape error in sub: {_meta_format(meta[0])}, {_meta_format(meta[1])}, {_meta_format(meta[2])}")
        return f"vec_sub({arguments[0]}, {arguments[1]}, {arguments[2]}, {arguments[3]});\n", None

    if name == "add":
        if len(arguments) != 4:
            raise ValueError("add(a, b, out, size) expects exactly 4 arguments")
        _expect_tensor(meta[0], "add a")
        _expect_tensor(meta[1], "add b")
        _expect_tensor(meta[2], "add out")
        _expect_scalar(meta[3], "add size")
        s0, s1, s2 = _meta_size(meta[0]), _meta_size(meta[1]), _meta_size(meta[2])
        if not (s0 == s1 == s2):
            raise ValueError(f"Shape error in add: {_meta_format(meta[0])}, {_meta_format(meta[1])}, {_meta_format(meta[2])}")
        return f"vec_add({arguments[0]}, {arguments[1]}, {arguments[2]}, {arguments[3]});\n", None

    if name == "scale":
        if len(arguments) != 4:
            raise ValueError("scale(a, scalar, out, size) expects exactly 4 arguments")
        _expect_tensor(meta[0], "scale a")
        _expect_scalar(meta[1], "scale scalar")
        _expect_tensor(meta[2], "scale out")
        _expect_scalar(meta[3], "scale size")
        if _meta_size(meta[0]) != _meta_size(meta[2]):
            raise ValueError(f"Shape error in scale: {_meta_format(meta[0])} -> {_meta_format(meta[2])}")
        return f"vec_scale({arguments[0]}, {arguments[1]}, {arguments[2]}, {arguments[3]});\n", None

    if name == "axpy":
        if len(arguments) != 5:
            raise ValueError("axpy(a, x, y, out, size) expects exactly 5 arguments")
        _expect_scalar(meta[0], "axpy a")
        _expect_tensor(meta[1], "axpy x")
        _expect_tensor(meta[2], "axpy y")
        _expect_tensor(meta[3], "axpy out")
        _expect_scalar(meta[4], "axpy size")
        s1, s2, s3 = _meta_size(meta[1]), _meta_size(meta[2]), _meta_size(meta[3])
        if not (s1 == s2 == s3):
            raise ValueError(f"Shape error in axpy: {_meta_format(meta[1])}, {_meta_format(meta[2])}, {_meta_format(meta[3])}")
        return f"vec_axpy({arguments[0]}, {arguments[1]}, {arguments[2]}, {arguments[3]}, {arguments[4]});\n", None

    if name == "sum":
        if len(arguments) != 2:
            raise ValueError("sum(a, size) expects exactly 2 arguments")
        _expect_tensor(meta[0], "sum a")
        _expect_scalar(meta[1], "sum size")
        return f"vec_sum({arguments[0]}, {arguments[1]})", _meta_scalar()

    global GLOBAL_FUNCS, GENERATED_C_FUNCS, COMPILED_VARIANTS

    if name in GLOBAL_FUNCS:
        func_node = GLOBAL_FUNCS[name]

        type_parts =[]
        for m in meta:
            if _meta_is_tensor(m): type_parts.append(f"tensor{_meta_size(m)}")
            elif _meta_is_string(m): type_parts.append("string")
            else: type_parts.append("scalar")
            
        types_str = "_".join(type_parts)
        variant_name = f"{name}_{types_str}" if types_str else name

        if variant_name not in COMPILED_VARIANTS:
            COMPILED_VARIANTS.add(variant_name)

            local_info = {}
            params_c =[]
            for i, p in enumerate(func_node.parameter_tokens):
                p_meta = meta[i] if i < len(meta) else _meta_scalar()
                local_info[p.value] = p_meta
                if _meta_is_string(p_meta): params_c.append(f"const char* {p.value}")
                elif _meta_is_tensor(p_meta): params_c.append(f"float* {p.value}")
                else: params_c.append(f"float {p.value}")

            func_c = f"float {variant_name}(" + ", ".join(params_c) + ") {\n"
            for z in func_node.lines:
                zc = compile_to_c(z, local_info)
                if zc: func_c += "    " + zc + (";\n" if not zc.endswith("\n") else "")
            func_c += "    return 0.0f;\n}\n\n"

            GENERATED_C_FUNCS += func_c
            
        arguments_c = ", ".join(arguments)
        return f"{variant_name}({arguments_c})", _meta_scalar()

    arguments_c = ", ".join(arguments)
    return f"{name}({arguments_c})", _meta_scalar()

# ==========================================
# PHASE 5: THE KORTEX-COMPILER (C-Generator)
# ==========================================

def compile_to_c(node, variable_info):
    
    # 1. Pure program (The skeleton for our .exe)
    if isinstance(node, ProgramNode):
        global GLOBAL_FUNCS, GENERATED_C_FUNCS, COMPILED_VARIANTS
        GLOBAL_FUNCS.clear()
        GENERATED_C_FUNCS = ""
        COMPILED_VARIANTS.clear()

        c_incs = "#include <stdio.h>\n#include <stdlib.h>\n#include <time.h>\n#include <math.h>\n#include <locale.h>\n\n"
        m_zeilen =[]
        
        # Erst nur sortieren
        for z in node.lines:
            if isinstance(z, CHeaderNode): 
                c_incs += f'#include "{z.filename}"\n' 
            elif isinstance(z, FunctionDefNode): 
                GLOBAL_FUNCS[z.name_token.value] = z
            else: 
                m_zeilen.append(z)

        c_main_in = ""
        for z in m_zeilen:
            zc = compile_to_c(z, variable_info)
            if zc: c_main_in += "    " + zc + (";\n" if not zc.endswith("\n") else "")

        # Tree Shaking 
        c_zuf = ""; c_mstart = ""
        if "k_random()" in c_main_in or "k_random()" in GENERATED_C_FUNCS:
            c_zuf += "unsigned int k_s;\nfloat k_random() { k_s^=k_s<<13; k_s^=k_s>>17; k_s^=k_s<<5; return (float)k_s/4294967295.0f; }\n\n"
            c_mstart += "    k_s=(unsigned int)time(NULL)^(unsigned int)(unsigned long long)&k_s; if(k_s==0) k_s=42; srand(k_s);\n"
            
        c_code_core_math = ""
        if "dot(" in c_main_in or "dot(" in GENERATED_C_FUNCS:
            c_code_core_math += "float dot(float* a, float* b, int size) {\n"
            c_code_core_math += "    float sum = 0.0f;\n"
            c_code_core_math += "    for(int i = 0; i < size; i++) sum += a[i] * b[i];\n"
            c_code_core_math += "    return sum;\n"
            c_code_core_math += "}\n\n"

        return c_incs + c_zuf + "// --- COMPILED KORTEX GENERICS ---\n" + c_code_core_math + GENERATED_C_FUNCS + "int main() {\n    setlocale(LC_ALL, \".UTF-8\");\n" + c_mstart + c_main_in + "    return 0;\n}\n"

    # 2-4. Expressions (Numbers, Variables, Math, Function expressions)
    if isinstance(node, (NumberNode, VariableAccessNode, MathNode)):
        code, _ = compile_expression(node, variable_info)
        return code

    # 5. Save variables / tensors
    if isinstance(node, AssignmentNode):
        name = node.name_token.value
        meta_old = _get_meta(variable_info, name)

        # Case A: Tensor-Literal e.g. [1.0, 2.0]
        if isinstance(node.value_node, TensorNode):
            element_infos = [compile_expression(e, variable_info) for e in node.value_node.elements]
            for _, emeta in element_infos:
                _expect_scalar(emeta, f"Tensor literal for '{name}'")
            elements_c = [ecode for ecode, _ in element_infos]
            size = len(elements_c)
            values_string = ", ".join(elements_c)

            if meta_old is None:
                variable_info[name] = _meta_tensor(size)
                return f"float {name}[{size}] = {{{values_string}}};\n"

            if not _meta_is_tensor(meta_old):
                raise ValueError(f"Type error: '{name}' was {_meta_format(meta_old)} and cannot become a Tensor")
            if _meta_size(meta_old) != size:
                raise ValueError(f"Shape error: '{name}' (Shape {size}) does not match the requirement.")
            return f"float __tmp_{name}[{size}] = {{{values_string}}};\nfor(int __i=0; __i<{size}; __i++) {name}[__i] = __tmp_{name}[__i];\n"

        # --- CASE B: Allocate memory for Tensor! (e.g. x = tensor(100)) ---
        elif isinstance(node.value_node, TensorCreateNode):
            size_code, size_meta = compile_expression(node.value_node.size_node, variable_info)
            _expect_scalar(size_meta, "tensor() Size")

            count = _number_as_int_if_possible(node.value_node.size_node)
            count_val = count if count is not None else size_code
            
            if meta_old is None:
                variable_info[name] = _meta_tensor(count_val)
                c_str = f"float {name}[{size_code}];\n"
                c_str += f"for(int __i=0; __i<{size_code}; __i++) {name}[__i] = 0.0f;\n"
                return c_str
            else:
                if not _meta_is_tensor(meta_old):
                    raise ValueError(f"Type error: '{name}' was Scalar, cannot become a Tensor.")
                # Simply clean the buffer (set to 0)
                return f"for(int __i=0; __i<{size_code}; __i++) {name}[__i] = 0.0f;\n"


        # --- CASE C: Normal Scalar number OR Text (String) ---
        else:
            value_code, value_meta = compile_expression(node.value_node, variable_info)
            
            # Create new variable
            if meta_old is None:
                if _meta_is_scalar(value_meta):
                    variable_info[name] = _meta_scalar()
                    return f"float {name} = {value_code};\n"
                elif _meta_is_string(value_meta):
                    variable_info[name] = _meta_string()
                    return f"const char* {name} = {value_code};\n"
                else:
                    raise ValueError(f"Type error: Assignment to '{name}' failed.")
                    
            # Variable already exists (Overwrite)
            else:
                if _meta_is_tensor(meta_old):
                    raise ValueError(f"Type error: Tensor '{name}' cannot be overwritten")
                    
                # Security check: Types must not be mixed!
                if _meta_is_string(meta_old) and not _meta_is_string(value_meta):
                    raise ValueError(f"Type error: '{name}' is text, cannot become a number!")
                if _meta_is_scalar(meta_old) and not _meta_is_scalar(value_meta):
                    raise ValueError(f"Type error: '{name}' is a number, cannot become text!")
                    
                return f"{name} = {value_code};\n"
            
    if isinstance(node, ArrayAssignmentNode):
        name = node.name_token.value
        meta = _get_meta(variable_info, name)
        _expect_tensor(meta, f"Array Write-Access '{name}'")
        
        idx_code, idx_meta = compile_expression(node.index_node, variable_info)
        _expect_scalar(idx_meta, "Array index must be number")
        
        value_code, value_meta = compile_expression(node.value_node, variable_info)
        _expect_scalar(value_meta, f"Value for {name}[] must be number")

        return f"{name}[(int)({idx_code})] = {value_code};\n"

    if isinstance(node, FunctionCallNode):
        code, _ = compile_function_call(node, variable_info)
        return code
    
    if isinstance(node, LoopNode):
        count = compile_to_c(node.count_node, variable_info)
        loop_code = f"for(int i = 0; i < {count}; i++) {{\n"
        for line in node.lines:
            line_code = compile_to_c(line, variable_info)
            if line_code is None:
                continue
            if not line_code.endswith("\n"):
                line_code += ";\n"
            loop_code += "        " + line_code
        loop_code += "    }\n"
        return loop_code

    if isinstance(node, IfNode):
        cond_code, cond_meta = compile_expression(node.condition, variable_info)
        _expect_scalar(cond_meta, "If-Condition")
        
        c_code = f"if ({cond_code}) {{\n"
        for line in node.if_lines:
            l_code = compile_to_c(line, variable_info)
            if l_code is not None:
                if not l_code.endswith("\n"): l_code += ";\n"
                c_code += "    " + l_code
        c_code += "    }\n"
        
        # If there is an "else" block:
        if node.else_lines is not None:
            c_code += "    else {\n"
            for line in node.else_lines:
                l_code = compile_to_c(line, variable_info)
                if l_code is not None:
                    if not l_code.endswith("\n"): l_code += ";\n"
                    c_code += "    " + l_code
            c_code += "    }\n"
        return c_code

    if isinstance(node, WhileNode):
        cond_code, cond_meta = compile_expression(node.condition, variable_info)
        _expect_scalar(cond_meta, "While-Condition")
        
        c_code = f"while ({cond_code}) {{\n"
        for line in node.lines:
            l_code = compile_to_c(line, variable_info)
            if l_code is not None:
                if not l_code.endswith("\n"): l_code += ";\n"
                c_code += "        " + l_code
        c_code += "    }\n"
        return c_code

    if isinstance(node, ReturnNode):
        value_code, value_meta = compile_expression(node.value_node, variable_info)
        _expect_scalar(value_meta, "return")
        return f"return {value_code};\n"

# ==========================================
# THE MAIN PROGRAM (Command line)
# ==========================================

def start_compiler():
    if len(sys.argv) < 2:
        print("Error: You have to provide a file!")
        print("Usage: kortex <your_script.k> [delete_c_code]")
        return
        
    file_path = sys.argv[1]
    delete_c_code = False
    if len(sys.argv) >= 3:
        delete_c_code = sys.argv[2].strip().lower() in ("1", "true", "yes", "y")
    
    # 2. Load the code from our own file!
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            source_code = file.read()
    except FileNotFoundError:
        print(f"Error: The file '{file_path}' does not exist.")
        return

    print(f"Reading '{file_path}' ...")
    
    # 3. Parse & compile to C
    my_tokens = lexer(source_code)
    my_tree = Parser(my_tokens).program()
    
    variable_info = {}
    try:
        finished_c_code = compile_to_c(my_tree, variable_info)
    except Exception as e:
        print(f"Compiler-Error: {e}")
        return
    
    # 4. Generate .exe
    base_name, _ = os.path.splitext(file_path) 
    c_file_name = f"{base_name}.c"
    exe_file_name = f"{base_name}.exe"
    
    with open(c_file_name, "w", encoding="utf-8") as file:
        file.write(finished_c_code)
        
    print(f"Compiling to '{exe_file_name}' (-O3 Maximum Performance) ...")
    try:
        kpkg_dir = os.path.join(os.path.expanduser("~"), ".kortex", "packages")
        subprocess.run(["gcc", c_file_name, "-o", exe_file_name, "-O3", "-lm", "-I", kpkg_dir], check=True)      
        print("Compilation successful!\n")

        # 5. Cleanup
        if delete_c_code:    
            os.remove(c_file_name)

        subprocess.run([f"./{exe_file_name}"])
        
    except Exception as e:
        print("Compile error:", e)

if __name__ == "__main__":
    start_compiler()
