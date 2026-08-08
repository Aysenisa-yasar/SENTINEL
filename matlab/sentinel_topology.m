function [G, nodeLabels, meta] = sentinel_topology(topology, catalogPath)
%SENTINEL_TOPOLOGY Load a SENTINEL topology exported by Python.
%   [G, nodeLabels, meta] = sentinel_topology('ieee33')
%   [G, nodeLabels, meta] = sentinel_topology('cigre_mv', catalogPath)
%
% Node identifiers in the JSON contract are zero-based. MATLAB graph node
% indices are one-based; conversion happens only in this adapter.

if nargin < 1 || isempty(topology), topology = 'ieee33'; end
if nargin < 2 || isempty(catalogPath)
    catalogPath = fullfile(fileparts(mfilename('fullpath')), 'topologies.json');
end
if ~isfile(catalogPath)
    [folder, ~, ~] = fileparts(catalogPath);
    if isempty(folder)
        catalogPath = fullfile(fileparts(mfilename('fullpath')), catalogPath);
    end
end

if ~isfile(catalogPath)
    error(['Topoloji katalogu bulunamadi: %s\n' ...
           'Once: python scripts/export_demo_topologies.py'], catalogPath);
end

fid = fopen(catalogPath, 'r', 'n', 'UTF-8');
if fid < 0, error('Topoloji katalogu acilamadi: %s', catalogPath); end
cleaner = onCleanup(@() fclose(fid)); %#ok<NASGU>
catalog = jsondecode(fscanf(fid, '%c'));
key = matlab.lang.makeValidName(char(topology));
if ~isfield(catalog, 'topologies') || ~isfield(catalog.topologies, key)
    error('Katalogda bilinmeyen topoloji: %s', char(topology));
end
meta = catalog.topologies.(key);

n = double(meta.n_nodes);
edges = double(meta.edges);
if isempty(edges)
    G = graph([], [], [], n);
else
    if isvector(edges), edges = reshape(edges, 1, 2); end
    G = graph(edges(:,1) + 1, edges(:,2) + 1, [], n);
end

nodeLabels = cell(n, 1);
indices = double([meta.nodes.index]);
if ~isequal(sort(indices), 0:n-1)
    error('Topoloji dugum indeksleri tam olarak 0..%d olmali.', n - 1);
end
for i = 1:n
    sourceIndex = find(indices == i - 1, 1);
    nodeLabels{i} = char(string(meta.nodes(sourceIndex).label));
end
end
