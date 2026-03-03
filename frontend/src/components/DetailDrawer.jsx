import { useState, useEffect } from 'react'
import {
  Drawer, Descriptions, Timeline, Table, Tag, Button,
  Typography, Divider, Spin, Space, Badge,
} from 'antd'
import { EditOutlined, ClockCircleOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { getOrderDetail } from '../api/client'
import AdhocEditModal from './AdhocEditModal'

const fmt   = (v) => (v ? dayjs(v).format('DD/MM/YYYY') : null)
const fmtDt = (v) => (v ? dayjs(v).format('DD/MM/YYYY HH:mm') : null)

const SEMAFORO_COLOR  = { V: 'success', G: 'warning', R: 'error' }
const SEMAFORO_LABEL  = { V: 'Verde', G: 'Giallo', R: 'Rosso' }

function buildTimeline(record) {
  const steps = [
    {
      label: 'Magazzino',
      date: record.date_passaggio_magazzino,
      fmt: fmt,
      extra: record.week_passaggio_ordine ? `Sett. ${record.week_passaggio_ordine}` : null,
    },
    {
      label: 'Inizio Picking',
      date: record.date_in_picking,
      fmt: fmtDt,
      extra: record.operatore_picking ? `Operatore: ${record.operatore_picking}` : null,
    },
    {
      label: 'Fine Picking',
      date: record.date_fine_picking,
      fmt: fmtDt,
      extra: record.ubicazione_prelevati ? `Ubicazione: ${record.ubicazione_prelevati}` : null,
    },
    {
      label: 'Inizio Lavorazione/Chk',
      date: record.date_inizio_lavorazione_o_chk,
      fmt: fmtDt,
    },
    {
      label: 'Cons. Lavorazione/Chk',
      date: record.date_consuntivo_lavorazione_o_chk,
      fmt: fmtDt,
    },
    {
      label: 'Imballo',
      date: record.date_imballo,
      fmt: fmtDt,
      extra: record.tipo_imballo ? `Tipo: ${record.tipo_imballo}` : null,
    },
    {
      label: 'Spedizione',
      date: record.date_spedizione,
      fmt: fmtDt,
      extra: record.tipologia_spedizione ? `Incoterm: ${record.tipologia_spedizione}` : null,
    },
    {
      label: 'Consegna',
      date: record.date_consegna,
      fmt: fmt,
    },
    {
      label: 'Anteprima fattura',
      date: record.anteprima_fattura_data,
      fmt: fmt,
    },
  ]

  return steps.map((s) => ({
    dot: s.date ? <ClockCircleOutlined style={{ color: '#1890ff' }} /> : undefined,
    color: s.date ? 'blue' : 'gray',
    children: (
      <div>
        <Typography.Text strong={!!s.date} type={s.date ? undefined : 'secondary'}>
          {s.label}
        </Typography.Text>
        {s.date && (
          <>
            <br />
            <Typography.Text>{s.fmt(s.date)}</Typography.Text>
            {s.extra && (
              <>
                <br />
                <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                  {s.extra}
                </Typography.Text>
              </>
            )}
          </>
        )}
      </div>
    ),
  }))
}

const auditColumns = [
  {
    title: 'Campo',
    dataIndex: 'field_name',
    key: 'field_name',
    width: 180,
  },
  {
    title: 'Prima',
    dataIndex: 'old_value',
    key: 'old_value',
    render: (v) => v ?? '—',
  },
  {
    title: 'Dopo',
    dataIndex: 'new_value',
    key: 'new_value',
    render: (v) => v ?? '—',
  },
  {
    title: 'Da',
    dataIndex: 'changed_by',
    key: 'changed_by',
    width: 120,
  },
  {
    title: 'Quando',
    dataIndex: 'changed_at',
    key: 'changed_at',
    width: 140,
    render: fmtDt,
  },
]

export default function DetailDrawer({ open, record, onClose }) {
  const [detail, setDetail]       = useState(null)
  const [loading, setLoading]     = useState(false)
  const [editOpen, setEditOpen]   = useState(false)

  const fetchDetail = async () => {
    if (!record) return
    setLoading(true)
    try {
      const data = await getOrderDetail(record.order_id, record.order_line_id)
      setDetail(data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (open && record) fetchDetail()
    else setDetail(null)
  }, [open, record])

  const d = detail || record

  return (
    <>
      <Drawer
        title={
          d ? (
            <Space>
              <span>Ordine {d.order_id} — Riga {d.order_line_id}</span>
              {d.semaforo && (
                <Tag color={SEMAFORO_COLOR[d.semaforo]}>
                  {SEMAFORO_LABEL[d.semaforo]}
                </Tag>
              )}
              {d.urgente && <Tag color="red">URGENTE</Tag>}
            </Space>
          ) : 'Dettaglio ordine'
        }
        open={open}
        onClose={onClose}
        width={720}
        extra={
          <Button
            icon={<EditOutlined />}
            type="primary"
            onClick={() => setEditOpen(true)}
            disabled={!d}
          >
            Modifica
          </Button>
        }
      >
        {loading && <Spin style={{ display: 'block', margin: '40px auto' }} />}

        {!loading && d && (
          <>
            {/* ── Anagrafica ── */}
            <Descriptions size="small" bordered column={2}>
              <Descriptions.Item label="Ragione sociale" span={2}>
                {d.ragione_sociale || '—'}
              </Descriptions.Item>
              <Descriptions.Item label="Cod. cliente">{d.customer_id || '—'}</Descriptions.Item>
              <Descriptions.Item label="Data ORDCL">{fmt(d.data_ordcl) || '—'}</Descriptions.Item>
              <Descriptions.Item label="Commessa">{d.commessa_id || '—'}</Descriptions.Item>
              <Descriptions.Item label="Incoterm">{d.tipologia_spedizione || '—'}</Descriptions.Item>
              <Descriptions.Item label="Semilavorati">
                {d.semilavorati_presenti ? 'Sì' : 'No'}
              </Descriptions.Item>
              <Descriptions.Item label="Commerciali">
                {d.commerciali_presenti ? 'Sì' : 'No'}
              </Descriptions.Item>
              <Descriptions.Item label="Fin. imp. SL">{fmt(d.date_fine_impegno_sl) || '—'}</Descriptions.Item>
              <Descriptions.Item label="Fin. imp. Comm.">{fmt(d.date_fine_impegno_commerciali) || '—'}</Descriptions.Item>
              <Descriptions.Item label="Note" span={2}>
                {d.note || '—'}
              </Descriptions.Item>
            </Descriptions>

            <Divider orientation="left">Timeline operativa</Divider>
            <Timeline items={buildTimeline(d)} mode="left" />

            <Divider orientation="left">Storico modifiche</Divider>
            <Table
              size="small"
              rowKey="id"
              columns={auditColumns}
              dataSource={detail?.audit_log || []}
              pagination={{ pageSize: 10, hideOnSinglePage: true }}
              locale={{ emptyText: 'Nessuna modifica registrata' }}
            />
          </>
        )}
      </Drawer>

      <AdhocEditModal
        open={editOpen}
        record={d}
        onClose={() => setEditOpen(false)}
        onSaved={fetchDetail}
      />
    </>
  )
}
