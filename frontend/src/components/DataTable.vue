<script setup>
import { ref, h } from 'vue'
import {
  IconChevronDown,
  IconChevronLeft,
  IconChevronRight,
  IconChevronsLeft,
  IconChevronsRight,
  IconCircleCheckFilled,
  IconDotsVertical,
  IconLayoutColumns,
  IconPencil,
  IconPlus,
} from '@tabler/icons-vue'
import {
  FlexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useVueTable,
} from '@tanstack/vue-table'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'

const sampleData = [
  {
    id: 1,
    title: 'Migrated auth to JWT + OAuth2',
    skill_area: 'Backend',
    impact: '94% fewer login errors',
    status: 'Done',
    date: 'Mar 14, 2026',
  },
  {
    id: 2,
    title: 'Optimised checkout API latency',
    skill_area: 'Performance',
    impact: 'P95: 800ms → 480ms',
    status: 'Done',
    date: 'Mar 11, 2026',
  },
  {
    id: 3,
    title: 'Led architecture review for v2 API',
    skill_area: 'Leadership',
    impact: 'Adopted org-wide by 6 engineers',
    status: 'Done',
    date: 'Mar 6, 2026',
  },
  {
    id: 4,
    title: 'Fixed critical payments bug in prod',
    skill_area: 'Backend',
    impact: 'Saved ~$18k MRR',
    status: 'Done',
    date: 'Feb 19, 2026',
  },
  {
    id: 5,
    title: 'Mentored 2 junior engineers',
    skill_area: 'Leadership',
    impact: 'Both shipped in 3 weeks',
    status: 'Done',
    date: 'Feb 12, 2026',
  },
  {
    id: 6,
    title: 'Added Redis caching layer',
    skill_area: 'Performance',
    impact: 'DB load down 60%',
    status: 'Done',
    date: 'Jan 28, 2026',
  },
  {
    id: 7,
    title: 'Wrote onboarding docs for new team',
    skill_area: 'Communication',
    impact: 'Ramp-up time cut by 2 days',
    status: 'Done',
    date: 'Jan 20, 2026',
  },
  {
    id: 8,
    title: 'Refactored billing module',
    skill_area: 'Backend',
    impact: 'Removed 800 lines of legacy code',
    status: 'Done',
    date: 'Jan 15, 2026',
  },
  {
    id: 9,
    title: 'Shipped dark mode support',
    skill_area: 'Frontend',
    impact: 'Top user request, 200 upvotes',
    status: 'Draft',
    date: 'Mar 17, 2026',
  },
  {
    id: 10,
    title: 'Set up CI/CD pipeline',
    skill_area: 'DevOps',
    impact: 'Deploy time: 40min → 8min',
    status: 'Draft',
    date: 'Mar 18, 2026',
  },
]

const sorting = ref([])
const columnFilters = ref([])
const columnVisibility = ref({})
const rowSelection = ref({})

const columns = [
  {
    id: 'select',
    header: ({ table }) =>
      h(Checkbox, {
        modelValue: table.getIsAllPageRowsSelected() || (table.getIsSomePageRowsSelected() && 'indeterminate'),
        'onUpdate:modelValue': (value) => table.toggleAllPageRowsSelected(!!value),
        'aria-label': 'Select all',
      }),
    cell: ({ row }) =>
      h(Checkbox, {
        modelValue: row.getIsSelected(),
        'onUpdate:modelValue': (value) => row.toggleSelected(!!value),
        'aria-label': 'Select row',
      }),
    enableSorting: false,
    enableHiding: false,
  },
  {
    accessorKey: 'title',
    header: 'Achievement',
    cell: ({ row }) => h('div', { class: 'font-medium' }, String(row.getValue('title'))),
    enableHiding: false,
  },
  {
    accessorKey: 'skill_area',
    header: 'Skill Area',
    cell: ({ row }) => h(Badge, { variant: 'outline' }, () => String(row.getValue('skill_area'))),
  },
  {
    accessorKey: 'impact',
    header: 'Impact',
    cell: ({ row }) => h('div', { class: 'text-muted-foreground text-sm' }, String(row.getValue('impact'))),
  },
  {
    accessorKey: 'status',
    header: 'Status',
    cell: ({ row }) => {
      const status = row.getValue('status')
      return h('div', { class: 'flex items-center gap-2' }, [
        status === 'Done'
          ? h(IconCircleCheckFilled, { class: 'h-4 w-4 text-emerald-500' })
          : h(IconPencil, { class: 'h-4 w-4 text-muted-foreground' }),
        h('span', {}, status),
      ])
    },
  },
  {
    accessorKey: 'date',
    header: 'Date',
    cell: ({ row }) => h('div', { class: 'text-muted-foreground text-sm' }, String(row.getValue('date'))),
  },
  {
    id: 'actions',
    cell: ({ row: _row }) =>
      h(
        DropdownMenu,
        {},
        {
          default: () => [
            h(
              DropdownMenuTrigger,
              { asChild: true },
              {
                default: () =>
                  h(
                    Button,
                    {
                      variant: 'ghost',
                      class: 'h-8 w-8 p-0',
                    },
                    {
                      default: () => [
                        h('span', { class: 'sr-only' }, 'Open menu'),
                        h(IconDotsVertical, { class: 'h-4 w-4' }),
                      ],
                    },
                  ),
              },
            ),
            h(
              DropdownMenuContent,
              { align: 'end' },
              {
                default: () => [
                  h(DropdownMenuItem, {}, () => 'Edit'),
                  h(DropdownMenuItem, {}, () => 'Duplicate'),
                  h(DropdownMenuSeparator, {}),
                  h(DropdownMenuItem, { class: 'text-destructive' }, () => 'Delete'),
                ],
              },
            ),
          ],
        },
      ),
  },
]

const table = useVueTable({
  get data() {
    return sampleData
  },
  columns,
  getCoreRowModel: getCoreRowModel(),
  getPaginationRowModel: getPaginationRowModel(),
  getSortedRowModel: getSortedRowModel(),
  getFilteredRowModel: getFilteredRowModel(),
  onSortingChange: (updaterOrValue) => {
    sorting.value = typeof updaterOrValue === 'function' ? updaterOrValue(sorting.value) : updaterOrValue
  },
  onColumnFiltersChange: (updaterOrValue) => {
    columnFilters.value = typeof updaterOrValue === 'function' ? updaterOrValue(columnFilters.value) : updaterOrValue
  },
  onColumnVisibilityChange: (updaterOrValue) => {
    columnVisibility.value =
      typeof updaterOrValue === 'function' ? updaterOrValue(columnVisibility.value) : updaterOrValue
  },
  onRowSelectionChange: (updaterOrValue) => {
    rowSelection.value = typeof updaterOrValue === 'function' ? updaterOrValue(rowSelection.value) : updaterOrValue
  },
  state: {
    get sorting() {
      return sorting.value
    },
    get columnFilters() {
      return columnFilters.value
    },
    get columnVisibility() {
      return columnVisibility.value
    },
    get rowSelection() {
      return rowSelection.value
    },
  },
})
</script>

<template>
  <div class="w-full flex-col justify-start gap-6">
    <div class="flex items-center justify-between px-4 lg:px-6 py-4">
      <h2 class="text-lg font-semibold">Recent Achievements</h2>
      <div class="flex items-center gap-2">
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <Button variant="outline" size="sm">
              <IconLayoutColumns />
              <span>Columns</span>
              <IconChevronDown />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" class="w-56">
            <template
              v-for="column in table
                .getAllColumns()
                .filter((column) => typeof column.accessorFn !== 'undefined' && column.getCanHide())"
              :key="column.id"
            >
              <DropdownMenuCheckboxItem
                class="capitalize"
                :model-value="column.getIsVisible()"
                @update:model-value="(value) => column.toggleVisibility(!!value)"
              >
                {{ column.id }}
              </DropdownMenuCheckboxItem>
            </template>
          </DropdownMenuContent>
        </DropdownMenu>
        <Button size="sm">
          <IconPlus />
          <span>Log Win</span>
        </Button>
      </div>
    </div>
    <div class="relative flex flex-col gap-4 overflow-auto px-4 lg:px-6">
      <div class="overflow-hidden rounded-lg border">
        <Table>
          <TableHeader class="bg-muted sticky top-0 z-10">
            <TableRow v-for="headerGroup in table.getHeaderGroups()" :key="headerGroup.id">
              <TableHead v-for="header in headerGroup.headers" :key="header.id" :col-span="header.colSpan">
                <FlexRender
                  v-if="!header.isPlaceholder"
                  :render="header.column.columnDef.header"
                  :props="header.getContext()"
                />
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <template v-if="table.getRowModel().rows.length">
              <TableRow
                v-for="row in table.getRowModel().rows"
                :key="row.id"
                :data-state="row.getIsSelected() && 'selected'"
              >
                <TableCell v-for="cell in row.getVisibleCells()" :key="cell.id">
                  <FlexRender :render="cell.column.columnDef.cell" :props="cell.getContext()" />
                </TableCell>
              </TableRow>
            </template>
            <TableRow v-else>
              <TableCell :col-span="columns.length" class="h-24 text-center"> No results. </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
      <div class="flex items-center justify-between px-4">
        <div class="text-muted-foreground hidden flex-1 text-sm lg:flex">
          {{ table.getFilteredSelectedRowModel().rows.length }} of {{ table.getFilteredRowModel().rows.length }} row(s)
          selected.
        </div>
        <div class="flex w-full items-center gap-8 lg:w-fit">
          <div class="hidden items-center gap-2 lg:flex">
            <Label for="rows-per-page" class="text-sm font-medium"> Rows per page </Label>
            <Select
              :model-value="table.getState().pagination.pageSize"
              @update:model-value="(value) => table.setPageSize(Number(value))"
            >
              <SelectTrigger id="rows-per-page" size="sm" class="w-20">
                <SelectValue :placeholder="`${table.getState().pagination.pageSize}`" />
              </SelectTrigger>
              <SelectContent side="top">
                <SelectItem v-for="pageSize in [10, 20, 30, 40, 50]" :key="pageSize" :value="`${pageSize}`">
                  {{ pageSize }}
                </SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="flex w-fit items-center justify-center text-sm font-medium">
            Page {{ table.getState().pagination.pageIndex + 1 }} of
            {{ table.getPageCount() }}
          </div>
          <div class="ml-auto flex items-center gap-2 lg:ml-0">
            <Button
              variant="outline"
              class="hidden h-8 w-8 p-0 lg:flex"
              :disabled="!table.getCanPreviousPage()"
              @click="table.setPageIndex(0)"
            >
              <span class="sr-only">Go to first page</span>
              <IconChevronsLeft />
            </Button>
            <Button
              variant="outline"
              class="size-8"
              size="icon"
              :disabled="!table.getCanPreviousPage()"
              @click="table.previousPage()"
            >
              <span class="sr-only">Go to previous page</span>
              <IconChevronLeft />
            </Button>
            <Button
              variant="outline"
              class="size-8"
              size="icon"
              :disabled="!table.getCanNextPage()"
              @click="table.nextPage()"
            >
              <span class="sr-only">Go to next page</span>
              <IconChevronRight />
            </Button>
            <Button
              variant="outline"
              class="hidden size-8 lg:flex"
              size="icon"
              :disabled="!table.getCanNextPage()"
              @click="table.setPageIndex(table.getPageCount() - 1)"
            >
              <span class="sr-only">Go to last page</span>
              <IconChevronsRight />
            </Button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
