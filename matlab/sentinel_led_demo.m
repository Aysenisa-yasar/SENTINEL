function sentinel_led_demo(source, mode, initialTopology, catalogPath)
%SENTINEL_LED_DEMO MATLAB mirror for SENTINEL's canonical JSONL demo feed.
%
%   sentinel_led_demo('scenario_example.jsonl', 'file')
%   sentinel_led_demo('live_feed.jsonl', 'live')
%   sentinel_led_demo('live_feed.jsonl', 'live', 'cigre_mv')
%
% Python remains the single source of truth. This client only renders scan,
% prediction, reveal and clear events. Requires MATLAB R2019b+; no toolbox.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(source), source = fullfile(here, 'scenario_example.jsonl'); end
if nargin < 2 || isempty(mode), mode = 'file'; end
if nargin < 3 || isempty(initialTopology), initialTopology = 'ieee33'; end
if nargin < 4 || isempty(catalogPath), catalogPath = fullfile(here, 'topologies.json'); end
source = char(source);
[sourceFolder, ~, ~] = fileparts(source);
if isempty(sourceFolder), source = fullfile(here, source); end

% Shared visual language: hidden/observed, candidates, prediction and truth.
C.hidden    = [0.02 0.10 0.18];
C.sensor    = [0.00 0.62 0.58];
C.scan      = [0.12 0.68 1.00];
C.candidate = [1.00 0.55 0.05];
C.predicted = [1.00 0.08 0.04];
C.truth     = [0.10 0.90 0.36];

fig = figure('Name', 'SENTINEL MATLAB Demo', 'Color', [0.01 0.035 0.065], ...
             'NumberTitle', 'off');
ax = axes(fig); hold(ax, 'on'); axis(ax, 'off');
G = graph(); h = []; nodeLabels = {}; currentTopology = '';
lastMask = []; truthRing = [];
lastScenario = ''; lastSequence = -1;
loadTopology(initialTopology);
paintBase(lastMask);
setTitle('Sebeke hazir', [0.78 0.90 1.00]);

switch lower(char(mode))
    case 'file'
        playFile(source);
    case 'live'
        followFile(source);
    otherwise
        error('mode ''file'' ya da ''live'' olmali.');
end

    function loadTopology(name)
        name = char(string(name));
        if strcmp(currentTopology, name) && ~isempty(h) && isgraphics(h), return; end
        [G, nodeLabels, meta] = sentinel_topology(name, catalogPath); %#ok<ASGLU>
        cla(ax);
        h = plot(ax, G, 'Layout', 'force', 'NodeFontSize', 8, ...
                 'EdgeColor', [0.16 0.34 0.46], 'LineWidth', 1.3, ...
                 'NodeLabel', nodeLabels, 'NodeLabelColor', [0.82 0.91 0.96], ...
                 'MarkerSize', 8);
        currentTopology = name;
        lastMask = ones(numnodes(G), 1);
        truthRing = [];
        axis(ax, 'off');
    end

    function ensureEventTopology(event)
        if isfield(event, 'topology')
            loadTopology(event.topology);
        end
    end

    function mask = eventMask(event)
        n = numnodes(G);
        if isfield(event, 'sensor_mask') && ~isempty(event.sensor_mask)
            mask = double(event.sensor_mask(:));
            if numel(mask) ~= n
                error('sensor_mask uzunlugu %d olmali; gelen %d.', n, numel(mask));
            end
        elseif numel(lastMask) == n
            mask = lastMask;
        else
            mask = ones(n, 1);
        end
        lastMask = mask;
    end

    function paintBase(mask)
        n = numnodes(G);
        if nargin < 1 || isempty(mask), mask = ones(n, 1); end
        deleteTruthRing();
        highlight(h, 1:n, 'NodeColor', C.hidden, 'MarkerSize', 8);
        observed = find(mask(:) > 0);
        if ~isempty(observed)
            highlight(h, observed, 'NodeColor', C.sensor, 'MarkerSize', 9);
        end
        drawnow;
    end

    function deleteTruthRing()
        if ~isempty(truthRing) && isgraphics(truthRing), delete(truthRing); end
        truthRing = [];
    end

    function drawTruthRing(nodeIndex)
        if nodeIndex < 1 || nodeIndex > numnodes(G), return; end
        truthRing = scatter(ax, h.XData(nodeIndex), h.YData(nodeIndex), 260, ...
            'Marker', 'o', 'MarkerEdgeColor', C.truth, 'MarkerFaceColor', 'none', ...
            'LineWidth', 2.4);
    end

    function indices = topCandidates(event)
        indices = [];
        if isfield(event, 'top_k') && ~isempty(event.top_k)
            values = event.top_k;
            indices = zeros(1, numel(values));
            for j = 1:numel(values), indices(j) = double(values(j).node) + 1; end
        elseif isfield(event, 'node_probs') && ~isempty(event.node_probs)
            [~, order] = sort(double(event.node_probs(:)), 'descend');
            indices = order(1:min(3, numel(order)))';
        end
    end

    function idx = predictedNode(event)
        idx = 0;
        if isfield(event, 'predicted_node')
            idx = double(event.predicted_node) + 1;
        elseif isfield(event, 'fault_node')
            idx = double(event.fault_node) + 1;
        elseif isfield(event, 'node')
            textNode = char(string(event.node));
            idx = find(strcmp(nodeLabels, textNode), 1);
            if isempty(idx), idx = 0; end
        end
    end

    function showScan(event)
        mask = eventMask(event);
        duration = fieldNumber(event, 'duration', 1.2);
        n = numnodes(G);
        stepPause = duration / max(n, 1);
        for node = 1:n
            if ~ishandle(fig), return; end
            paintBase(mask);
            highlight(h, node, 'NodeColor', C.scan, 'MarkerSize', 13);
            setTitle('Olcumler taraniyor...', C.scan);
            drawnow; pause(stepPause);
        end
        paintBase(mask);
    end

    function showPrediction(event)
        mask = eventMask(event); paintBase(mask);
        candidates = topCandidates(event);
        if ~isempty(candidates)
            highlight(h, candidates, 'NodeColor', C.candidate, 'MarkerSize', 12);
        end
        predicted = predictedNode(event);
        if predicted >= 1 && predicted <= numnodes(G)
            highlight(h, predicted, 'NodeColor', C.predicted, 'MarkerSize', 17);
        end
        confidence = fieldNumber(event, 'confidence', 0);
        faultType = fieldText(event, 'fault_type_tr', 'Ariza');
        setTitle(sprintf('TAHMIN - %s | dugum %d | guven %.1f%%', ...
                 faultType, predicted - 1, 100 * confidence), C.predicted);
        drawnow;
    end

    function showReveal(event)
        mask = eventMask(event); paintBase(mask);
        candidates = topCandidates(event);
        if ~isempty(candidates)
            highlight(h, candidates, 'NodeColor', C.candidate, 'MarkerSize', 12);
        end
        predicted = predictedNode(event);
        truth = double(event.true_node) + 1;
        if predicted >= 1 && predicted <= numnodes(G)
            highlight(h, predicted, 'NodeColor', C.predicted, 'MarkerSize', 17);
        end
        if truth >= 1 && truth <= numnodes(G)
            drawTruthRing(truth);
        end
        if predicted == truth
            result = 'ISABET'; colour = C.truth;
        else
            result = sprintf('ISKA - gercek dugum %d', truth - 1); colour = C.candidate;
        end
        setTitle(result, colour); drawnow;
    end

    function handleLine(line)
        line = strtrim(char(line));
        if isempty(line) || line(1) == '#', return; end
        try
            event = jsondecode(line);
        catch err
            warning('JSON okunamadi; satir atlandi: %s', err.message); return;
        end
        try
            legacy = isfield(event, 'cmd') && ~isfield(event, 'event');
            if ~legacy
                if ~isfield(event, 'protocol') || ~strcmp(char(string(event.protocol)), 'sentinel.demo')
                    warning('Canonical olayda protocol sentinel.demo olmali.'); return;
                end
                if ~isfield(event, 'schema') || double(event.schema) ~= 1
                    warning('Desteklenmeyen demo schema.'); return;
                end
                if isfield(event, 'scenario_id') && isfield(event, 'seq')
                    scenario = char(string(event.scenario_id)); seq = double(event.seq);
                    if strcmp(scenario, lastScenario) && seq <= lastSequence, return; end
                    lastScenario = scenario; lastSequence = seq;
                end
            end
            ensureEventTopology(event);
            if isfield(event, 'n_nodes') && double(event.n_nodes) ~= numnodes(G)
                warning('Olay n_nodes=%d, topoloji n_nodes=%d; olay reddedildi.', ...
                        double(event.n_nodes), numnodes(G)); return;
            end
            if isfield(event, 'sensor_mask') && ~isempty(event.sensor_mask) && ...
                    numel(event.sensor_mask) ~= numnodes(G)
                warning('sensor_mask topolojiyle uyusmuyor; olay reddedildi.'); return;
            end
            kind = '';
            if isfield(event, 'event'), kind = char(string(event.event));
            elseif isfield(event, 'cmd'), kind = char(string(event.cmd)); end
            switch lower(kind)
                case 'scan'
                    showScan(event);
                case {'prediction', 'fault'}
                    predicted = predictedNode(event);
                    candidates = topCandidates(event);
                    if predicted < 1 || predicted > numnodes(G) || ...
                            any(candidates < 1 | candidates > numnodes(G))
                        warning('Prediction dugum indeksi gecersiz; olay reddedildi.'); return;
                    end
                    showPrediction(event);
                case {'reveal', 'truth.reveal'}
                    if ~isfield(event, 'true_node')
                        warning('reveal olayinda true_node eksik.'); return;
                    end
                    truth = double(event.true_node) + 1;
                    if truth < 1 || truth > numnodes(G)
                        warning('Reveal true_node gecersiz; olay reddedildi.'); return;
                    end
                    showReveal(event);
                case 'clear'
                    paintBase(eventMask(event)); setTitle('Sebeke saglikli', C.sensor);
                case 'wait'
                    pause(fieldNumber(event, 'seconds', 1));
                otherwise
                    warning('Bilinmeyen demo olayi: %s', kind);
            end
        catch err
            warning('Demo olayi islenemedi: %s', err.message);
        end
    end

    function playFile(path)
        fid = fopen(path, 'r', 'n', 'UTF-8');
        if fid < 0, error('Senaryo dosyasi acilamadi: %s', path); end
        cleaner = onCleanup(@() fclose(fid)); %#ok<NASGU>
        while ~feof(fid) && ishandle(fig)
            line = fgetl(fid);
            if ischar(line), handleLine(line); end
        end
    end

    function followFile(path)
        pos = 0;
        fprintf('Canli MATLAB akisi: %s (pencereyi kapatarak cikabilirsiniz)\n', path);
        while ishandle(fig)
            if isfile(path)
                info = dir(path);
                if info.bytes < pos, pos = 0; end  % producer reset/truncate
                completeFile = endsWithNewline(path);
                fid = fopen(path, 'r', 'n', 'UTF-8');
                if fid >= 0
                    cleaner = onCleanup(@() fclose(fid)); %#ok<NASGU>
                    fseek(fid, pos, 'bof');
                    while true
                        lineStart = ftell(fid);
                        line = fgetl(fid);
                        if ~ischar(line), break; end
                        if ftell(fid) >= info.bytes && ~completeFile
                            fseek(fid, lineStart, 'bof');
                            break;
                        end
                        handleLine(line);
                    end
                    pos = ftell(fid);
                    clear cleaner;
                end
            end
            pause(0.15);
        end
    end

    function yes = endsWithNewline(path)
        info = dir(path);
        if isempty(info) || info.bytes == 0, yes = true; return; end
        fid = fopen(path, 'rb');
        if fid < 0, yes = false; return; end
        cleaner = onCleanup(@() fclose(fid)); %#ok<NASGU>
        fseek(fid, -1, 'eof');
        yes = fread(fid, 1, 'uint8') == 10;
    end

    function value = fieldNumber(event, name, fallback)
        if isfield(event, name), value = double(event.(name)); else, value = fallback; end
    end

    function value = fieldText(event, name, fallback)
        if isfield(event, name), value = char(string(event.(name))); else, value = fallback; end
    end

    function setTitle(text, colour)
        title(ax, sprintf('SENTINEL | %s | %s', upper(currentTopology), text), ...
              'Color', colour, 'FontWeight', 'bold');
    end
end
