import { useState, useEffect, useCallback } from 'react'
import { Table, Tag, Tooltip, Button, Space, Typography } from 'antd'
import { CheckOutlined, CloseOutlined, ReloadOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { getOrders } from '../api/client'

const fmt = (v) => (v ? dayjs(v).format('DD/MM/YY') : '—')
const fmtDt = (v) => (v ? dayjs(v).format('DD/MM/YY HH:mm') : '—')
const BoolCell = ({ v }) =>
  v ? (
    <CheckOutlined style={{ color: '#52c41a' }} />
  ) : (
    <CloseOutlined style={{ color: '#d9d9d9' }} />
  )

const SEMAFORO_COLOR = { V: '#52c41a', G: '#faad14', R: '#f5222d' }
const SEMAFORO_LABEL = { V: 'Verde', G: 'Giallo', R: 'Rosso' }

function SemaforoCell({ value }) {
  if (!value) return '—'
  return (
    <Tooltip title={SEMAFORO_LABEL[value]}>
      <span
        style={{
          display: 'inline-block',
          width: 14,
          height: 14,
          borderRadius: '50%',
          background: SEMAFORO_COLOR[value] || '#ccc',
        }}
      />
    </Tooltip>
  )
}

const columns = [
  // ── IDENTIFICAZIONE ─────────────────────────────────────────────────────
  {
    title: 'Identificazione',
    children: [
      {
        title: '',
        dataIndex: 'semaforo',
        key: 'semaforo',
        width: 36,
        fixed: 'left',
        render: (v) => <SemaforoCell value={v} />,
      },
      {
        title: 'Ordine',
        dataIndex: 'order_id',
        key: 'order_id',
        width: 100,
        fixed: 'left',
        sorter: true,
        render: (v) => <Typography.Text strong>{v}</Typography.Text>,
      },
      {
        title: 'Riga',
        dataIndex: 'order_line_id',
        key: 'order_line_id',
        width: 64,
        fixed: 'left',
      },
      {
        title: 'Data ORDCL',
        dataIndex: 'data_ordcl',
        key: 'data_ordcl',
        width: 96,
        sorter: true,
        render: fmt,
      },
    ],
  },

  // ── CLIENTE ──────────────────────────────────────────────────────────────
  {
    title: 'Cliente',
    children: [
      {
        title: 'Ragione sociale',
        dataIndex: 'ragione_sociale',
        key: 'ragione_sociale',
        width: 180,
        ellipsis: true,
        sorter: true,
        render: (v) => v || '—',
      },
      {
        title: 'Cod.',
        dataIndex: 'customer_id',
        key: 'customer_id',
        width: 80,
        render: (v) => v || '—',
      },
    ],
  },

  // ── MAGAZZINO ────────────────────────────────────────────────────────────
  {
    title: 'Magazzino',
    children: [
      {
        title: 'Pass. magazzino',
        dataIndex: 'date_passaggio_magazzino',
        key: 'date_passaggio_magazzino',
        width: 110,
        sorter: true,
        render: fmt,
      },
      {
        title: 'Sett.',
        dataIndex: 'week_passaggio_ordine',
        key: 'week_passaggio_ordine',
        width: 56,
        render: (v) => v ?? '—',
      },
    ],
  },

  // ── PRODUZIONE ───────────────────────────────────────────────────────────
  {
    title: 'Produzione',
    children: [
      {
        title: 'Ass.',
        dataIndex: 'programmazione_assemblaggio',
        key: 'programmazione_assemblaggio',
        width: 48,
        render: (v) => <BoolCell v={v} />,
      },
      {
        title: 'Urg.',
        dataIndex: 'urgente',
        key: 'urgente',
        width: 48,
        render: (v) => v ? <Tag color="red">URG</Tag> : <BoolCell v={false} />,
      },
      {
        title: 'Man.',
        dataIndex: 'manutenzione',
        key: 'manutenzione',
        width: 48,
        render: (v) => <BoolCell v={v} />,
      },
      {
        title: 'Tip.',
        dataIndex: 'tipologia_flag',
        key: 'tipologia_flag',
        width: 48,
        render: (v) => <BoolCell v={v} />,
      },
    ],
  },

  // ── CONTENUTO ────────────────────────────────────────────────────────────
  {
    title: 'Contenuto',
    children: [
      {
        title: 'Semi.',
        dataIndex: 'semilavorati_presenti',
        key: 'semilavorati_presenti',
        width: 56,
        render: (v) => <BoolCell v={v} />,
      },
      {
        title: 'Comm.',
        dataIndex: 'commerciali_presenti',
        key: 'commerciali_presenti',
        width: 60,
        render: (v) => <BoolCell v={v} />,
      },
    ],
  },

  // ── IMPEGNI ──────────────────────────────────────────────────────────────
  {
    title: 'Impegni',
    children: [
      {
        title: 'Fine imp. SL',
        dataIndex: 'date_fine_impegno_sl',
        key: 'date_fine_impegno_sl',
        width: 96,
        sorter: true,
        render: fmt,
      },
      {
        title: 'Fine imp. Comm.',
        dataIndex: 'date_fine_impegno_commerciali',
        key: 'date_fine_impegno_commerciali',
        width: 110,
        sorter: true,
        render: fmt,
      },
    ],
  },

  // ── COMMESSA ─────────────────────────────────────────────────────────────
  {
    title: 'Commessa',
    children: [
      {
        title: 'Commessa',
        dataIndex: 'commessa_id',
        key: 'commessa_id',
        width: 96,
        render: (v) => v || '—',
      },
      {
        title: 'Incoterm',
        dataIndex: 'tipologia_spedizione',
        key: 'tipologia_spedizione',
        width: 90,
        ellipsis: true,
        render: (v) => v || '—',
      },
    ],
  },

  // ── PICKING ──────────────────────────────────────────────────────────────
  {
    title: 'Picking',
    children: [
      {
        title: 'Inizio',
        dataIndex: 'date_in_picking',
        key: 'date_in_picking',
        width: 110,
        sorter: true,
        render: fmtDt,
      },
      {
        title: 'Sett.',
        dataIndex: 'week_picking',
        key: 'week_picking',
        width: 52,
        render: (v) => v ?? '—',
      },
      {
        title: 'Fine',
        dataIndex: 'date_fine_picking',
        key: 'date_fine_picking',
        width: 110,
        sorter: true,
        render: fmtDt,
      },
      {
        title: 'Operatore',
        dataIndex: 'operatore_picking',
        key: 'operatore_picking',
        width: 100,
        ellipsis: true,
        render: (v) => v || '—',
      },
      {
        title: 'Ubicazione',
        dataIndex: 'ubicazione_prelevati',
        key: 'ubicazione_prelevati',
        width: 100,
        ellipsis: true,
        render: (v) => v || '—',
      },
    ],
  },

  // ── LAVORAZIONI ──────────────────────────────────────────────────────────
  {
    title: 'Lavorazioni',
    children: [
      {
        title: 'Inizio lav./chk',
        dataIndex: 'date_inizio_lavorazione_o_chk',
        key: 'date_inizio_lavorazione_o_chk',
        width: 120,
        sorter: true,
        render: fmtDt,
      },
      {
        title: 'Cons. lav./chk',
        dataIndex: 'date_consuntivo_lavorazione_o_chk',
        key: 'date_consuntivo_lavorazione_o_chk',
        width: 120,
        sorter: true,
        render: fmtDt,
      },
    ],
  },

  // ── IMBALLO ──────────────────────────────────────────────────────────────
  {
    title: 'Imballo',
    children: [
      {
        title: 'Imb.',
        dataIndex: 'imballato',
        key: 'imballato',
        width: 48,
        render: (v) => <BoolCell v={v} />,
      },
      {
        title: 'Data imballo',
        dataIndex: 'date_imballo',
        key: 'date_imballo',
        width: 110,
        sorter: true,
        render: fmtDt,
      },
      {
        title: 'Sett.',
        dataIndex: 'week_imballo',
        key: 'week_imballo',
        width: 52,
        render: (v) => v ?? '—',
      },
      {
        title: 'Tipo imballo',
        dataIndex: 'tipo_imballo',
        key: 'tipo_imballo',
        width: 120,
        ellipsis: true,
        render: (v) => v || '—',
      },
      {
        title: 'Pronto att.',
        dataIndex: 'status_pronto_attesa_imballo',
        key: 'status_pronto_attesa_imballo',
        width: 80,
        render: (v) => <BoolCell v={v} />,
      },
    ],
  },

  // ── SPEDIZIONE ───────────────────────────────────────────────────────────
  {
    title: 'Spedizione',
    children: [
      {
        title: 'Att. sped.',
        dataIndex: 'imballi_in_attesa_spedizione',
        key: 'imballi_in_attesa_spedizione',
        width: 72,
        render: (v) => <BoolCell v={v} />,
      },
      {
        title: 'Data sped.',
        dataIndex: 'date_spedizione',
        key: 'date_spedizione',
        width: 110,
        sorter: true,
        render: fmtDt,
      },
      {
        title: 'Sett.',
        dataIndex: 'week_spedizione',
        key: 'week_spedizione',
        width: 52,
        render: (v) => v ?? '—',
      },
      {
        title: 'Data consegna',
        dataIndex: 'date_consegna',
        key: 'date_consegna',
        width: 104,
        sorter: true,
        render: fmt,
      },
      {
        title: 'Parz.',
        dataIndex: 'spedito_parziale',
        key: 'spedito_parziale',
        width: 52,
        render: (v) => <BoolCell v={v} />,
      },
    ],
  },

  // ── FATTURA ──────────────────────────────────────────────────────────────
  {
    title: 'Fattura',
    children: [
      {
        title: 'Anteprima fattura',
        dataIndex: 'anteprima_fattura_data',
        key: 'anteprima_fattura_data',
        width: 120,
        sorter: true,
        render: fmt,
      },
    ],
  },
]

export default function OrderTable({ filters, onRowClick }) {
  const [data, setData]       = useState([])
  const [loading, setLoading] = useState(false)
  const [pagination, setPagination] = useState({ current: 1, pageSize: 50, total: 0 })
  const [sorter, setSorter]   = useState({ field: 'order_id', order: 'ascend' })

  const fetchData = useCallback(
    async (page = 1, pageSize = 50, sort = sorter) => {
      setLoading(true)
      try {
        const res = await getOrders({
          ...filters,
          page,
          page_size: pageSize,
          sort_by:  sort.field  || 'order_id',
          sort_dir: sort.order === 'descend' ? 'desc' : 'asc',
        })
        setData(res.items)
        setPagination((prev) => ({ ...prev, current: page, pageSize, total: res.total }))
      } catch {
        // errore gestito silenziosamente; in produzione aggiungere notification
      } finally {
        setLoading(false)
      }
    },
    [filters, sorter]
  )

  useEffect(() => {
    fetchData(1, pagination.pageSize, sorter)
  }, [filters])

  const handleTableChange = (pag, _, sort) => {
    const newSorter = sort.field ? sort : sorter
    setSorter(newSorter)
    fetchData(pag.current, pag.pageSize, newSorter)
  }

  return (
    <div>
      <Space style={{ marginBottom: 8 }}>
        <Typography.Text type="secondary">
          {pagination.total} record trovati
        </Typography.Text>
        <Button
          size="small"
          icon={<ReloadOutlined />}
          onClick={() => fetchData(pagination.current, pagination.pageSize, sorter)}
        >
          Aggiorna
        </Button>
      </Space>

      <Table
        rowKey={(r) => `${r.order_id}-${r.order_line_id}`}
        columns={columns}
        dataSource={data}
        loading={loading}
        pagination={{
          ...pagination,
          showSizeChanger: true,
          pageSizeOptions: ['25', '50', '100', '200'],
          showTotal: (t, [f, l]) => `${f}–${l} di ${t}`,
        }}
        onChange={handleTableChange}
        scroll={{ x: 'max-content' }}
        size="small"
        bordered
        onRow={(record) => ({
          onClick: () => onRowClick(record),
          style: { cursor: 'pointer' },
        })}
        rowClassName={(r) =>
          r.urgente ? 'row-urgente' : ''
        }
      />

      <style>{`
        .row-urgente td { background: #fff1f0 !important; }
        .ant-table-cell { white-space: nowrap; }
      `}</style>
    </div>
  )
}
