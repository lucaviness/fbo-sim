-- Keep every table on one page: before each table, ask LaTeX for enough vertical space to hold it
-- (\needspace); if there is not enough room, the whole table moves to the next page instead of
-- splitting. Height is estimated from the number of rows and how much each row will wrap.
local function cell_text(cell)
  return pandoc.utils.stringify(cell.contents or cell)
end

local function row_lines(row, ncol)
  local m = 1
  for _, cell in ipairs(row.cells) do
    local width = 95 / ncol                       -- rough characters per column at \small
    local n = math.ceil(#cell_text(cell) / width)
    if n > m then m = n end
  end
  return m
end

function Table(tbl)
  if not FORMAT:match("latex") then return nil end
  local ncol = #tbl.colspecs
  local lines = 4                                  -- caption, rules, spacing
  for _, row in ipairs(tbl.head.rows) do lines = lines + row_lines(row, ncol) end
  for _, body in ipairs(tbl.bodies) do
    for _, row in ipairs(body.body) do lines = lines + row_lines(row, ncol) * 1.05 end
  end
  local cap = pandoc.utils.stringify(tbl.caption.long or {})
  lines = lines + math.ceil(#cap / 110)
  if lines > 42 then return nil end                -- genuinely long: let it break
  return { pandoc.RawBlock("latex", string.format("\\needspace{%d\\baselineskip}", math.ceil(lines))), tbl }
end
