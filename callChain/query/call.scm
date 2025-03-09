;; Regular function calls
(function_call_expression
  function: [
    (qualified_name (name) @call.function)
    (name) @call.function
    (variable_name (name)) @call.function
  ]) @reference.call

;; Static method calls (Class::method())
(scoped_call_expression
  scope: (_) @call.scope
  name: (name) @call.function) @reference.call

;; Method calls ($object->method())
(member_call_expression
  object: (_) @call.object
  name: (name) @call.function) @reference.call
