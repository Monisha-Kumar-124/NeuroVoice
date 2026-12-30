import 'package:material_ui/material_ui.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../models/neurovoice_models.dart';
import '../providers/communication_provider.dart';
import '../theme/app_theme.dart';
import '../utils/intent_constants.dart';

class CommunicationHistoryScreen extends StatefulWidget {
  const CommunicationHistoryScreen({super.key});

  @override
  State<CommunicationHistoryScreen> createState() => _CommunicationHistoryScreenState();
}

class _CommunicationHistoryScreenState extends State<CommunicationHistoryScreen> {
  final _searchCtrl = TextEditingController();
  String _intentFilter = '';
  DateTimeRange? _dateRange;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _applyFilters();
    });
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _applyFilters() {
    return context.read<CommunicationProvider>().fetchHistory(
          search: _searchCtrl.text,
          intent: _intentFilter,
          dateFrom: _dateRange?.start,
          dateTo: _dateRange?.end,
        );
  }

  Future<void> _pickDateRange() async {
    final now = DateTime.now();
    final picked = await showDateRangePicker(
      context: context,
      firstDate: DateTime(now.year - 2),
      lastDate: now.add(const Duration(days: 1)),
      initialDateRange: _dateRange,
    );
    if (picked != null && mounted) {
      setState(() => _dateRange = picked);
      await _applyFilters();
    }
  }

  String _formatDate(String? iso) {
    if (iso == null) return '';
    try {
      final dt = DateTime.parse(iso).toLocal();
      return DateFormat('MMM d, y • h:mm a').format(dt);
    } catch (_) {
      return iso;
    }
  }

  void _showDetail(CommunicationRecord rec) {
    final meta = IntentConstants.byKey(rec.intent);
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: AppTheme.surfaceNavy,
      builder: (_) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(meta.icon, color: meta.color, size: 28),
                const SizedBox(width: 10),
                Text(meta.label, style: Theme.of(context).textTheme.titleLarge),
              ],
            ),
            const SizedBox(height: 12),
            Text(rec.sentence, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
            const SizedBox(height: 14),
            Text('Confidence: ${(rec.confidence * 100).toStringAsFixed(1)}%'),
            Text('Status: ${rec.status}'),
            Text('Priority: ${rec.priority}'),
            Text('Source: ${rec.source}${rec.isSimulated ? ' (SIMULATED)' : ''}'),
            Text('Language: ${rec.language.toUpperCase()}'),
            Text('Caregiver Notified: ${rec.caregiverNotified ? 'Yes' : 'No'}'),
            Text('Time: ${_formatDate(rec.createdAt)}'),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final comm = context.watch<CommunicationProvider>();

    return Scaffold(
      appBar: AppBar(title: const Text('Communication History')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 14, 14, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _searchCtrl,
                        decoration: InputDecoration(
                          hintText: 'Search messages or intents...',
                          prefixIcon: const Icon(Icons.search),
                          suffixIcon: _searchCtrl.text.isNotEmpty
                              ? IconButton(
                                  icon: const Icon(Icons.clear),
                                  onPressed: () {
                                    _searchCtrl.clear();
                                    _applyFilters();
                                    setState(() {});
                                  },
                                )
                              : null,
                        ),
                        onSubmitted: (_) => _applyFilters(),
                      ),
                    ),
                    const SizedBox(width: 8),
                    IconButton(
                      tooltip: 'Filter by Date Range',
                      icon: Icon(
                        Icons.date_range,
                        color: _dateRange != null ? AppTheme.cyan : AppTheme.mutedSlate,
                      ),
                      onPressed: _pickDateRange,
                    ),
                    const SizedBox(width: 4),
                    DropdownButton<String>(
                      value: _intentFilter,
                      dropdownColor: AppTheme.surfaceNavy,
                      items: [
                        const DropdownMenuItem(value: '', child: Text('All')),
                        ...IntentConstants.all
                            .map((m) => DropdownMenuItem(value: m.key, child: Text(m.label))),
                      ],
                      onChanged: (v) {
                        setState(() => _intentFilter = v ?? '');
                        _applyFilters();
                      },
                    ),
                  ],
                ),
                if (_dateRange != null) ...[
                  const SizedBox(height: 8),
                  InputChip(
                    avatar: const Icon(Icons.calendar_today, size: 16, color: AppTheme.cyan),
                    label: Text(
                      '${DateFormat('MMM d').format(_dateRange!.start)} – '
                      '${DateFormat('MMM d, y').format(_dateRange!.end)}',
                    ),
                    onDeleted: () {
                      setState(() => _dateRange = null);
                      _applyFilters();
                    },
                  ),
                ],
              ],
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              onRefresh: _applyFilters,
              child: comm.history.isEmpty
                  ? ListView(
                      children: const [
                        Padding(
                          padding: EdgeInsets.all(32),
                          child: Center(
                            child: Text('No communication records found.',
                                style: TextStyle(color: AppTheme.mutedSlate)),
                          ),
                        ),
                      ],
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.symmetric(horizontal: 14),
                      itemCount: comm.history.length,
                      itemBuilder: (context, idx) {
                        final rec = comm.history[idx];
                        final meta = IntentConstants.byKey(rec.intent);
                        return Padding(
                          padding: const EdgeInsets.only(bottom: 8),
                          child: Card(
                            child: ListTile(
                              onTap: () => _showDetail(rec),
                              leading: CircleAvatar(
                                backgroundColor: meta.color.withValues(alpha: 0.2),
                                child: Icon(meta.icon, color: meta.color),
                              ),
                              title: Text(rec.sentence),
                              subtitle: Text(
                                '${meta.label} • ${(rec.confidence * 100).toStringAsFixed(0)}% • ${rec.status}\n${_formatDate(rec.createdAt)}',
                                style: const TextStyle(fontSize: 12, color: AppTheme.mutedSlate),
                              ),
                              isThreeLine: true,
                              trailing: rec.caregiverNotified
                                  ? const Icon(Icons.notifications_active, color: AppTheme.dangerRed)
                                  : null,
                            ),
                          ),
                        );
                      },
                    ),
            ),
          ),
        ],
      ),
    );
  }
}
