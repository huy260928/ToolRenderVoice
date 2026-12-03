import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:http/http.dart' as http;
import 'package:audioplayers/audioplayers.dart';

void main() {
  runApp(const VoiceAiApp());
}

class VoiceAiApp extends StatelessWidget {
  const VoiceAiApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'VoiceAI Studio - Audio to Text',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF2563EB),
          primary: const Color(0xFF2563EB),
          surface: Colors.white,
        ),
        scaffoldBackgroundColor: const Color(0xFFF8FAFC),
        fontFamily: 'Roboto',
      ),
      home: const MainDashboardScreen(),
    );
  }
}

class TimestampSegment {
  final int id;
  final double start;
  final double end;
  final String text;
  final String? speaker;

  TimestampSegment({
    required this.id,
    required this.start,
    required this.end,
    required this.text,
    this.speaker,
  });

  factory TimestampSegment.fromJson(Map<String, dynamic> json) {
    return TimestampSegment(
      id: json['id'] ?? 0,
      start: (json['start'] as num?)?.toDouble() ?? 0.0,
      end: (json['end'] as num?)?.toDouble() ?? 0.0,
      text: json['text'] ?? '',
      speaker: json['speaker'],
    );
  }
}

class KeywordItem {
  final String term;
  final String definition;
  final String category;

  KeywordItem({
    required this.term,
    required this.definition,
    required this.category,
  });

  factory KeywordItem.fromJson(Map<String, dynamic> json) {
    return KeywordItem(
      term: json['term'] ?? '',
      definition: json['definition'] ?? '',
      category: json['category'] ?? 'Chung',
    );
  }
}

class MainDashboardScreen extends StatefulWidget {
  const MainDashboardScreen({super.key});

  @override
  State<MainDashboardScreen> createState() => _MainDashboardScreenState();
}

class _MainDashboardScreenState extends State<MainDashboardScreen> with SingleTickerProviderStateMixin {
  final String apiBaseUrl = 'http://127.0.0.1:8000';
  final AudioPlayer _audioPlayer = AudioPlayer();

  late TabController _tabController;
  final TextEditingController _chatController = TextEditingController();

  PlatformFile? _selectedFile;
  List<int>? _fileBytes;
  bool _isProcessing = false;
  Duration _currentPosition = Duration.zero;
  Duration _totalDuration = Duration.zero;
  PlayerState _playerState = PlayerState.stopped;

  // Data
  String _fullText = '';
  List<TimestampSegment> _segments = [];
  String _summaryOverview = '';
  List<String> _summaryKeyPoints = [];
  List<String> _summaryActions = [];
  List<KeywordItem> _keywords = [];
  String _translatedText = '';
  List<TimestampSegment> _translatedSegments = [];
  bool _isTranslating = false;
  String _selectedLanguage = 'en';

  static const List<Map<String, String>> _supportedLanguages = [
    {'code': 'en', 'name': 'Tiếng Anh (English)'},
    {'code': 'vi', 'name': 'Tiếng Việt (Vietnamese)'},
    {'code': 'zh', 'name': 'Tiếng Trung - Giản thể'},
    {'code': 'zh-TW', 'name': 'Tiếng Trung - Phồn thể'},
    {'code': 'ja', 'name': 'Tiếng Nhật (Japanese)'},
    {'code': 'ko', 'name': 'Tiếng Hàn (Korean)'},
    {'code': 'th', 'name': 'Tiếng Thái (Thai)'},
    {'code': 'id', 'name': 'Tiếng Indonesia (Indonesian)'},
    {'code': 'ms', 'name': 'Tiếng Malaysia (Malay)'},
    {'code': 'hi', 'name': 'Tiếng Hindi (Hindi)'},
    {'code': 'km', 'name': 'Tiếng Khmer (Campuchia)'},
    {'code': 'lo', 'name': 'Tiếng Lào (Lao)'},
    {'code': 'tl', 'name': 'Tiếng Tagalog (Philippines)'},
    {'code': 'fr', 'name': 'Tiếng Pháp (French)'},
    {'code': 'de', 'name': 'Tiếng Đức (German)'},
    {'code': 'es', 'name': 'Tiếng Tây Ban Nha (Spanish)'},
    {'code': 'pt', 'name': 'Tiếng Bồ Đào Nha (Portuguese)'},
    {'code': 'it', 'name': 'Tiếng Ý (Italian)'},
    {'code': 'ru', 'name': 'Tiếng Nga (Russian)'},
    {'code': 'uk', 'name': 'Tiếng Ukraine (Ukrainian)'},
    {'code': 'nl', 'name': 'Tiếng Hà Lan (Dutch)'},
    {'code': 'pl', 'name': 'Tiếng Ba Lan (Polish)'},
    {'code': 'sv', 'name': 'Tiếng Thụy Điển (Swedish)'},
    {'code': 'tr', 'name': 'Tiếng Thổ Nhĩ Kỳ (Turkish)'},
    {'code': 'ar', 'name': 'Tiếng Ả Rập (Arabic)'},
  ];

  final List<Map<String, String>> _chatMessages = [
    {
      'role': 'assistant',
      'content': 'Xin chào! Tôi là trợ lý AI. Sau khi phân tích đoạn ghi âm, bạn có thể hỏi tôi bất kỳ điều gì về nội dung này.'
    }
  ];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);

    _audioPlayer.onPositionChanged.listen((pos) {
      if (mounted) setState(() => _currentPosition = pos);
    });

    _audioPlayer.onDurationChanged.listen((dur) {
      if (mounted) setState(() => _totalDuration = dur);
    });

    _audioPlayer.onPlayerStateChanged.listen((state) {
      if (mounted) setState(() => _playerState = state);
    });
  }

  @override
  void dispose() {
    _audioPlayer.dispose();
    _tabController.dispose();
    _chatController.dispose();
    super.dispose();
  }

  Future<void> _pickAudioFile() async {
    try {
      final files = await FilePicker.pickFiles(
        type: FileType.custom,
        allowedExtensions: ['mp3', 'wav', 'm4a', 'ogg', 'aac', 'webm'],
      );

      if (files.isNotEmpty) {
        final picked = files.first;
        final bytes = await picked.readAsBytes();
        setState(() {
          _selectedFile = picked;
          _fileBytes = bytes;
        });

        if (picked.path != null) {
          await _audioPlayer.setSource(DeviceFileSource(picked.path!));
        } else {
          await _audioPlayer.setSource(BytesSource(bytes));
        }
      }
    } catch (e) {
      _showSnackbar('Lỗi chọn tệp: $e');
    }
  }

  Future<void> _processAudioPipeline() async {
    if (_selectedFile == null) {
      _showSnackbar('Vui lòng chọn file âm thanh trước');
      return;
    }

    setState(() => _isProcessing = true);

    try {
      final uri = Uri.parse('$apiBaseUrl/api/process-all');
      final request = http.MultipartRequest('POST', uri);

      if (_fileBytes != null) {
        request.files.add(http.MultipartFile.fromBytes(
          'file',
          _fileBytes!,
          filename: _selectedFile!.name,
        ));
      } else if (_selectedFile!.path != null) {
        request.files.add(await http.MultipartFile.fromPath(
          'file',
          _selectedFile!.path!,
          filename: _selectedFile!.name,
        ));
      }

      request.fields['target_language'] = _selectedLanguage;

      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);

      if (response.statusCode == 200) {
        final data = jsonDecode(utf8.decode(response.bodyBytes));
        
        final trans = data['transcription'] ?? {};
        final sum = data['summary'] ?? {};
        final kw = data['keywords'] ?? {};
        final transLang = data['translation'];

        setState(() {
          _fullText = trans['full_text'] ?? '';
          _segments = ((trans['segments'] as List?) ?? [])
              .map((s) => TimestampSegment.fromJson(s))
              .toList();

          _summaryOverview = sum['overview'] ?? '';
          _summaryKeyPoints = List<String>.from(sum['key_points'] ?? []);
          _summaryActions = List<String>.from(sum['action_items'] ?? []);

          _keywords = ((kw['keywords'] as List?) ?? [])
              .map((k) => KeywordItem.fromJson(k))
              .toList();

          if (transLang != null) {
            _translatedText = transLang['translated_full_text'] ?? '';
            _translatedSegments = ((transLang['translated_segments'] as List?) ?? [])
                .map((s) => TimestampSegment.fromJson(s))
                .toList();
          }
        });

        _showSnackbar('Phân tích âm thanh thành công!');
      } else {
        String detail = '${response.statusCode}';
        try {
          final errJson = jsonDecode(utf8.decode(response.bodyBytes));
          detail = errJson['detail']?.toString() ?? detail;
        } catch (_) {}
        _showSnackbar('Lỗi từ server: $detail');
      }
    } catch (e) {
      _showSnackbar('Lỗi kết nối API: $e');
    } finally {
      setState(() => _isProcessing = false);
    }
  }

  Future<void> _translateTranscript(String targetLanguage) async {
    if (_fullText.isEmpty && _segments.isEmpty) {
      _showSnackbar('Vui lòng tải và phân tích âm thanh trước!');
      return;
    }

    setState(() => _isTranslating = true);

    try {
      final res = await http.post(
        Uri.parse('$apiBaseUrl/api/translate'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'full_text': _fullText,
          'segments': _segments
              .map((s) => {
                    'id': s.id,
                    'start': s.start,
                    'end': s.end,
                    'text': s.text,
                    'speaker': s.speaker,
                  })
              .toList(),
          'target_language': targetLanguage,
        }),
      );

      if (res.statusCode == 200) {
        final data = jsonDecode(utf8.decode(res.bodyBytes));
        setState(() {
          _translatedText = data['translated_full_text'] ?? '';
          _translatedSegments = ((data['translated_segments'] as List?) ?? [])
              .map((s) => TimestampSegment.fromJson(s))
              .toList();
        });
        _showSnackbar('Đã dịch xong sang ${targetLanguage.toUpperCase()}!');
      } else {
        _showSnackbar('Lỗi dịch thuật: ${res.statusCode}');
      }
    } catch (e) {
      _showSnackbar('Lỗi kết nối dịch thuật: $e');
    } finally {
      if (mounted) setState(() => _isTranslating = false);
    }
  }

  Future<void> _sendChatMessage() async {
    final text = _chatController.text.trim();
    if (text.isEmpty || _segments.isEmpty) return;

    setState(() {
      _chatMessages.add({'role': 'user', 'content': text});
      _chatController.clear();
      _chatMessages.add({'role': 'assistant', 'content': 'Đang tìm kiếm thông tin...'});
    });

    try {
      final res = await http.post(
        Uri.parse('$apiBaseUrl/api/chat'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'question': text,
          'full_text': _fullText,
          'segments': _segments.map((s) => {
            'id': s.id,
            'start': s.start,
            'end': s.end,
            'text': s.text,
            'speaker': s.speaker
          }).toList(),
          'history': []
        }),
      );

      if (res.statusCode == 200) {
        final data = jsonDecode(utf8.decode(res.bodyBytes));
        setState(() {
          _chatMessages.removeLast();
          _chatMessages.add({'role': 'assistant', 'content': data['answer'] ?? ''});
        });
      }
    } catch (e) {
      setState(() {
        _chatMessages.removeLast();
        _chatMessages.add({'role': 'assistant', 'content': 'Có lỗi xảy ra: $e'});
      });
    }
  }

  void _showSnackbar(String msg) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  String _formatTime(double seconds) {
    final m = (seconds ~/ 60).toString().padLeft(2, '0');
    final s = (seconds.toInt() % 60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  @override
  Widget build(BuildContext context) {
    final isDesktop = MediaQuery.of(context).size.width > 900;

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.record_voice_over, color: Color(0xFF2563EB)),
            SizedBox(width: 10),
            Text(
              'VoiceAI Studio',
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 20),
            ),
          ],
        ),
        actions: [
          Container(
            margin: const EdgeInsets.only(right: 16),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: Colors.green.shade50,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: Colors.green.shade300),
            ),
            child: const Row(
              children: [
                Icon(Icons.circle, color: Colors.green, size: 8),
                SizedBox(width: 6),
                Text('Cross-Platform Ready', style: TextStyle(color: Colors.green, fontSize: 12)),
              ],
            ),
          )
        ],
        backgroundColor: Colors.white,
        elevation: 1,
      ),
      body: isDesktop ? _buildDesktopLayout() : _buildMobileLayout(),
    );
  }

  Widget _buildDesktopLayout() {
    return Row(
      children: [
        Expanded(
          flex: 6,
          child: Padding(
            padding: const EdgeInsets.all(16.0),
            child: Column(
              children: [
                _buildUploadAndControlsCard(),
                const SizedBox(height: 16),
                Expanded(child: _buildTranscriptCard()),
              ],
            ),
          ),
        ),
        Expanded(
          flex: 5,
          child: Padding(
            padding: const EdgeInsets.all(16.0),
            child: _buildAiInsightsCard(),
          ),
        ),
      ],
    );
  }

  Widget _buildMobileLayout() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(12),
      child: Column(
        children: [
          _buildUploadAndControlsCard(),
          const SizedBox(height: 16),
          SizedBox(height: 350, child: _buildTranscriptCard()),
          const SizedBox(height: 16),
          SizedBox(height: 500, child: _buildAiInsightsCard()),
        ],
      ),
    );
  }

  Widget _buildUploadAndControlsCard() {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: Colors.grey.shade200),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                ElevatedButton.icon(
                  onPressed: _pickAudioFile,
                  icon: const Icon(Icons.file_upload_outlined),
                  label: const Text('Chọn Tệp Âm Thanh'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF2563EB),
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    _selectedFile != null ? _selectedFile!.name : 'Chưa có file nào',
                    style: TextStyle(color: Colors.grey.shade700, fontSize: 13),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                const SizedBox(width: 12),
                ElevatedButton.icon(
                  onPressed: _isProcessing ? null : _processAudioPipeline,
                  icon: _isProcessing
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : const Icon(Icons.auto_awesome),
                  label: Text(_isProcessing ? 'Đang phân tích...' : 'Phân Tích AI'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.indigo,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                ),
              ],
            ),
            if (_selectedFile != null) ...[
              const Divider(height: 24),
              Row(
                children: [
                  IconButton(
                    icon: Icon(_playerState == PlayerState.playing ? Icons.pause_circle_filled : Icons.play_circle_fill),
                    color: const Color(0xFF2563EB),
                    iconSize: 36,
                    onPressed: () {
                      if (_playerState == PlayerState.playing) {
                        _audioPlayer.pause();
                      } else {
                        _audioPlayer.resume();
                      }
                    },
                  ),
                  Text(_formatTime(_currentPosition.inSeconds.toDouble()), style: const TextStyle(fontSize: 12)),
                  Expanded(
                    child: Slider(
                      value: _currentPosition.inSeconds.toDouble().clamp(0.0, _totalDuration.inSeconds.toDouble() > 0 ? _totalDuration.inSeconds.toDouble() : 1.0),
                      max: _totalDuration.inSeconds.toDouble() > 0 ? _totalDuration.inSeconds.toDouble() : 1.0,
                      onChanged: (val) {
                        _audioPlayer.seek(Duration(seconds: val.toInt()));
                      },
                    ),
                  ),
                  Text(_formatTime(_totalDuration.inSeconds.toDouble()), style: const TextStyle(fontSize: 12)),
                ],
              ),
            ]
          ],
        ),
      ),
    );
  }

  Widget _buildTranscriptCard() {
    final currentSec = _currentPosition.inSeconds.toDouble();

    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: Colors.grey.shade200),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Row(
              children: [
                Icon(Icons.notes, color: Color(0xFF2563EB), size: 20),
                SizedBox(width: 8),
                Text('Văn Bản Chép Lời (Bấm câu để phát lại)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
              ],
            ),
            const Divider(height: 20),
            Expanded(
              child: _segments.isEmpty
                  ? Center(
                      child: Text(
                        'Chưa có dữ liệu chép lời.\nHãy chọn file âm thanh và bấm "Phân Tích AI".',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: Colors.grey.shade400, fontSize: 13),
                      ),
                    )
                  : ListView.builder(
                      itemCount: _segments.length,
                      itemBuilder: (context, idx) {
                        final seg = _segments[idx];
                        final isPlaying = currentSec >= seg.start && currentSec <= seg.end;

                        return Container(
                          margin: const EdgeInsets.only(bottom: 8),
                          decoration: BoxDecoration(
                            color: isPlaying ? const Color(0xFFEFF6FF) : Colors.transparent,
                            borderRadius: BorderRadius.circular(8),
                            border: isPlaying ? Border.all(color: const Color(0xFFBFDBFE)) : null,
                          ),
                          child: ListTile(
                            dense: true,
                            leading: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(
                                color: isPlaying ? const Color(0xFF2563EB) : Colors.grey.shade200,
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Text(
                                _formatTime(seg.start),
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.bold,
                                  color: isPlaying ? Colors.white : Colors.grey.shade700,
                                ),
                              ),
                            ),
                            title: Text(
                              seg.text,
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: isPlaying ? FontWeight.bold : FontWeight.normal,
                                color: isPlaying ? const Color(0xFF1E3A8A) : Colors.black87,
                              ),
                            ),
                            onTap: () {
                              _audioPlayer.seek(Duration(seconds: seg.start.toInt()));
                              _audioPlayer.resume();
                            },
                          ),
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildAiInsightsCard() {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: Colors.grey.shade200),
      ),
      child: Column(
        children: [
          TabBar(
            controller: _tabController,
            labelColor: const Color(0xFF2563EB),
            unselectedLabelColor: Colors.grey.shade600,
            indicatorColor: const Color(0xFF2563EB),
            tabs: const [
              Tab(icon: Icon(Icons.summarize, size: 18), text: 'Tóm Tắt'),
              Tab(icon: Icon(Icons.label, size: 18), text: 'Thuật Ngữ'),
              Tab(icon: Icon(Icons.translate, size: 18), text: 'Dịch Thuật'),
              Tab(icon: Icon(Icons.smart_toy, size: 18), text: 'Trợ Lý AI'),
            ],
          ),
          Expanded(
            child: TabBarView(
              controller: _tabController,
              children: [
                _buildSummaryTab(),
                _buildKeywordsTab(),
                _buildTranslationTab(),
                _buildChatTab(),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSummaryTab() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Tổng Quan:', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
          const SizedBox(height: 6),
          Text(_summaryOverview.isNotEmpty ? _summaryOverview : 'Chưa có bản tóm tắt.', style: const TextStyle(fontSize: 13, height: 1.4)),
          const Divider(height: 24),
          const Text('Các Ý Trọng Tâm:', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
          const SizedBox(height: 6),
          ..._summaryKeyPoints.map((kp) => Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('• ', style: TextStyle(fontWeight: FontWeight.bold)),
                    Expanded(child: Text(kp, style: const TextStyle(fontSize: 13))),
                  ],
                ),
              )),
          const Divider(height: 24),
          const Text('Hành Động / Quyết Định:', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
          const SizedBox(height: 6),
          ..._summaryActions.map((act) => Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.check_circle_outline, size: 16, color: Colors.green),
                    const SizedBox(width: 6),
                    Expanded(child: Text(act, style: const TextStyle(fontSize: 13))),
                  ],
                ),
              )),
        ],
      ),
    );
  }

  Widget _buildKeywordsTab() {
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _keywords.length,
      itemBuilder: (context, idx) {
        final kw = _keywords[idx];
        return Card(
          elevation: 0,
          color: const Color(0xFFF1F5F9),
          margin: const EdgeInsets.only(bottom: 10),
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(kw.term, style: const TextStyle(fontWeight: FontWeight.bold, color: Color(0xFF1E40AF), fontSize: 14)),
                    Chip(
                      label: Text(kw.category, style: const TextStyle(fontSize: 10)),
                      padding: EdgeInsets.zero,
                      materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Text(kw.definition, style: TextStyle(fontSize: 12, color: Colors.grey.shade800)),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildTranslationTab() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Text('Ngôn ngữ đích:', style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(width: 12),
              Expanded(
                child: DropdownButton<String>(
                  isExpanded: true,
                  value: _selectedLanguage,
                  items: _supportedLanguages
                      .map((lang) => DropdownMenuItem<String>(
                            value: lang['code'],
                            child: Text(lang['name'] ?? '', overflow: TextOverflow.ellipsis),
                          ))
                      .toList(),
                  onChanged: (val) {
                    if (val != null) {
                      setState(() => _selectedLanguage = val);
                      if (_fullText.isNotEmpty || _segments.isNotEmpty) {
                        _translateTranscript(val);
                      }
                    }
                  },
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton.icon(
              onPressed: _isTranslating ? null : () => _translateTranscript(_selectedLanguage),
              icon: _isTranslating
                  ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.translate, size: 16),
              label: Text(_isTranslating ? 'Đang dịch...' : 'Tiến Hành Dịch'),
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFFEEF2FF),
                foregroundColor: const Color(0xFF4338CA),
                elevation: 0,
              ),
            ),
          ),
          const SizedBox(height: 12),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFFF8FAFC),
              border: Border.all(color: Colors.grey.shade300),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Text(
              _translatedText.isNotEmpty ? _translatedText : 'Bản dịch sẽ xuất hiện tại đây khi phân tích hoặc khi chọn ngôn ngữ.',
              style: const TextStyle(fontSize: 13, height: 1.4),
            ),
          ),
          if (_translatedSegments.isNotEmpty) ...[
            const SizedBox(height: 12),
            const Text('Chi tiết theo mốc thời gian:', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 12, color: Colors.black54)),
            const SizedBox(height: 6),
            ..._translatedSegments.map((seg) => ListTile(
                  dense: true,
                  contentPadding: const EdgeInsets.symmetric(horizontal: 6, vertical: 0),
                  leading: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEEF2FF),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      _formatTime(seg.start),
                      style: const TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF4338CA)),
                    ),
                  ),
                  title: Text(seg.text, style: const TextStyle(fontSize: 12.5)),
                  onTap: () {
                    _audioPlayer.seek(Duration(seconds: seg.start.toInt()));
                    _audioPlayer.resume();
                  },
                )),
          ],
        ],
      ),
    );
  }

  Widget _buildChatTab() {
    return Column(
      children: [
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.all(12),
            itemCount: _chatMessages.length,
            itemBuilder: (context, idx) {
              final msg = _chatMessages[idx];
              final isUser = msg['role'] == 'user';
              return Align(
                alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                child: Container(
                  margin: const EdgeInsets.symmetric(vertical: 4),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  constraints: const BoxConstraints(maxWidth: 320),
                  decoration: BoxDecoration(
                    color: isUser ? const Color(0xFF2563EB) : const Color(0xFFE2E8F0),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    msg['content'] ?? '',
                    style: TextStyle(color: isUser ? Colors.white : Colors.black87, fontSize: 13),
                  ),
                ),
              );
            },
          ),
        ),
        Container(
          padding: const EdgeInsets.all(8),
          decoration: BoxDecoration(
            color: Colors.white,
            border: Border(top: BorderSide(color: Colors.grey.shade200)),
          ),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _chatController,
                  decoration: const InputDecoration(
                    hintText: 'Đặt câu hỏi về nội dung...',
                    isDense: true,
                    border: InputBorder.none,
                    contentPadding: EdgeInsets.symmetric(horizontal: 8, vertical: 8),
                  ),
                  onSubmitted: (_) => _sendChatMessage(),
                ),
              ),
              IconButton(
                icon: const Icon(Icons.send, color: Color(0xFF2563EB)),
                onPressed: _sendChatMessage,
              ),
            ],
          ),
        ),
      ],
    );
  }
}
