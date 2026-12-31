function simular()
  % CE1112. Ejecutar con "simular" en GNU Octave desde esta carpeta.
  % Las únicas dependencias son Octave y el paquete signal (butter).
  pkg load signal
  raiz = fileparts(fileparts(mfilename('fullpath')));
  doc = fullfile(raiz, 'Documentacion', 'datos');
  tmp = fullfile(raiz, 'build');
  if ~isfolder(doc), mkdir(doc); end
  if ~isfolder(tmp), mkdir(tmp); end
  fs = 20e6 / 1333;
  D = 100;
  [~,neg] = fminbnd(@(x) -sum(sin((1:5)*x)), 0, pi/3, optimset('TolX',1e-12));
  M = -neg;
  % Forma de onda ARB, sin offset ni amplitud (se ajustan en el generador).
  fase = 2*pi*(0:1023)'/1024;
  arb = sum(sin(fase*(1:5)),2);
  arb = arb/max(abs(arb));
  dlmwrite(fullfile(raiz,'Circuito','multitono.csv'),arb,'precision','%.9f');
  assert(abs(M-3.96217336) < 1e-7);
  [b,a] = butter(2, 25*2/fs, 'high');
  [e,g] = butter(2, 1500*2/fs, 'low');
  q = round(65536 * [b, a(2:3); e, g(2:3)]);
  q(1,2) = -2*q(1,1);  % cero doble en DC
  q(2,2) = 65536 + sum(q(2,4:5)) - 2*q(2,1);  % ganancia DC unitaria
  radios = arrayfun(@(j) max(abs(roots([65536 q(j,4:5)]))), 1:2);
  assert(all(radios < 1));
  disp('Coeficientes Q15.16 y radios de los polos'); disp(q); disp(radios);
  fprintf('Fs = %.6f Hz, M = %.9f, pico por línea = %.6f mV\n',fs,M,250/M);
  % El espectro se estima por mínimos cuadrados, sin suponer una FFT coherente.
  tabla = fopen(fullfile(doc, 'resultados.tex'), 'w');
  assert(tabla >= 0);
  fprintf(tabla, '%% Generado por Simulacion/simular.m\n');
  for k = 1:2
    id = char(64+k);
    r = ensayo(k,150,225,1,75,fs,D,M,q);
    o = ensayo(k,150.2,226,1,75,fs,D,M,q);
    assert(r.saturacion == 0 && o.saturacion == 0);
    assert(r.minimo > 0 && r.maximo < 5);
    at = -20*log10(abs(analogica(k,fs/2)));
    fprintf('%s: canal %.5f..%.5f V, pin %.5f..%.5f V, rechazo %.3f/%.3f dB, Nyquist %.3f dB\n', ...
            id,r.minimo,r.maximo,min(r.pin)/1000,max(r.pin)/1000,r.rechazo,o.rechazo,at);
    fprintf('Amplitudes (mV pico), filas: suma, tono, multitono\n');
    disp(r.amp);
    assert(r.rechazo > 40);
    fprintf(tabla,'\\newcommand{\\fila%s}{%.3f--%.3f & %.2f & %.2f & %.2f & %.2f}\n', ...
            id,r.minimo,r.maximo,at,r.caida,r.rechazo,o.rechazo);
    % Ventana común de 20 ms en régimen permanente.
    sel = find(r.t >= .32 & r.t < .34);
    ms = 1000*(r.t(sel)-r.t(sel(1)));
    for j=1:3
      xy = [ms,r.mv(sel,j)/1000];
      dlmwrite(fullfile(doc,sprintf('%s%d.dat',id,j-1)),xy,'delimiter',' ','precision','%.6f');
    end
    f = (0:10:8000)';
    dlmwrite(fullfile(doc,[id 'a.dat']), [f/1000,20*log10(abs(analogica(k,f)))], ...
             'delimiter',' ','precision','%.5f');
    if k == 2
      assert(o.rechazo > 50 && r.caida < 1);
      for j=1:6
        fprintf(tabla,'\\newcommand{\\linea%s}{%d & %.2f & %.2f & %.2f}\n', ...
                char(64+j),r.f(j),r.amp(:,j));
      end
      guardar(tmp,'p75',r);
      tl = ensayo(2,150,250,1,50,fs,D,M,q);
      assert(tl.rechazo > 30 && tl.saturacion == 0);
      guardar(tmp,'p50',tl);
      fprintf(tabla,'\\newcommand{\\rechazoCincuenta}{%.2f}\n',tl.rechazo);
      pp = ensayo(2,150,225,.5,75,fs,D,M,q);
      fprintf(tabla,'\\newcommand{\\rangoPP}{%.3f--%.3f}\n',pp.minimo,pp.maximo);
      fprintf(tabla,'\\newcommand{\\pinB}{%.3f--%.3f}\n',min(r.pin)/1000,max(r.pin)/1000);
      fprintf('50 Hz, tono de 250 Hz: %.2f dB. Prueba 1 Vpp: %.3f..%.3f V\n',tl.rechazo,pp.minimo,pp.maximo);
      % Modelo de retención del DAC de 8 bits y RC a 20 subpasos por muestra.
      v = kron(3.3*r.dac/255,ones(20,1));
      alfa = exp(-1/(20*fs*1e3*100e-9));
      vrc = filter(1-alfa,[1 -alfa],v);
      idx = (sel(1)-1)*20+(1:1200)';
      dlmwrite(fullfile(doc,'salida.dat'),[(idx-idx(1))*1000/(20*fs),v(idx,2),vrc(idx,2)], ...
               'delimiter',' ','precision','%.5f');
      fprintf('DAC modo 1: %.3f..%.3f V. RC: %.3f..%.3f V\n', ...
              min(v(idx,2)),max(v(idx,2)), min(vrc(idx,2)),max(vrc(idx,2)));
    end
  end
  fclose(tabla);
  % Barrido de todos los múltiplos impares hasta la quinta armónica.
  for fb = 75:150:750
    z = ensayo(2,150,fb,1,75,fs,D,M,q);
    fprintf('Tono %3d Hz, rechazo mínimo %.2f dB, recortes %d\n',fb,z.rechazo,z.saturacion);
    assert(z.rechazo > 50 && z.saturacion == 0);
  end
  fprintf('Pruebas de Octave superadas.\n');
end

function H = analogica(k,f)
  s = 2i*pi*f;
  if k == 1
    H = 1./(1 + s*1e3*100e-9);
  else
    H = 1./(1+s*(4700+10000)*10e-9+s.^2*4700*10000*20e-9*10e-9);
  end
end

function y = redq(x, c)
  % Enteros exactos representados en double. La suma queda por debajo de 2^53.
  y = zeros(size(x));
  x1=0; x2=0; y1=0; y2=0;
  for n = 1:length(x)
    a = c(1)*x(n)+c(2)*x1+c(3)*x2-c(4)*y1-c(5)*y2;
    y(n) = round(a/65536);
    x2=x1; x1=x(n); y2=y1; y1=y(n);
  end
  assert(max(abs(y)) < 2^31);
end

function r = ensayo(k,fa,fb,ap,familia,fs,D,M,q)
  t=(0:round(.45*fs)-1)'/fs;
  f=[fa*(1:5),fb];
  pk=1.5*[.25/M*ones(1,5),ap];
  E=exp(2i*pi*t*f);
  H=analogica(k,f);
  v=2.5+imag(E*(pk.*H).');
  % Red adaptadora, con S1 cerrado. Fuente del ADC idealizada en mV calibrados.
  G=1/5700+1/4700+1/32000;
  Had=(1/5700)./(G+2i*pi*f*10e-9);
  pin=round(1e3*((2.5/5700+3.3/32000)/G+imag(E*(pk.*H.*Had).')));
  assert(all(pin>=150 & pin<=2450));
  x=round((pin-664)*3000/(1919-664))-1500;
  u=redq(redq(x*65536,q(1,:)),q(2,:));
  d=[zeros(D,1); u(1:end-D)];
  dd=[zeros(2*D,1); u(1:end-2*D)];
  if familia==50
    h=round((u+d+dd)/3);
    s=d-h;
  elseif k==1
    h=round((u+d)/2);
    s=u-h;
  else
    h=round((u+2*d+dd)/4);
    s=d-h;
  end
  mv=[x,round([s h]/65536)];
  mv(1:3001,2:3)=0;  % mismo silenciamiento inicial que en el ESP32
  dac=128+round(120*mv./[2000 1750 500]);
  r.saturacion=nnz(dac<0 | dac>255);
  assert(max(abs([h;s])) < 2^31);
  I=t>=.2;
  F=[ones(nnz(I),1),real(E(I,:)),imag(E(I,:))];
  P=F\mv(I,:);
  A=hypot(P(2:7,:),P(8:13,:)).';
  r.rechazo=-20*log10(max([A(2,1:5)./A(1,1:5),A(3,6)/A(1,6)]));
  r.caida=-20*log10(A(3,5)/(1000*pk(5)));
  r.minimo=min(v); r.maximo=max(v);
  r.amp=A; r.mv=mv; r.dac=dac; r.t=t; r.f=f; r.pin=pin;
end

function guardar(tmp,nombre,r)
  dlmwrite(fullfile(tmp,[nombre '.txt']),[r.pin,r.mv,r.dac],'delimiter',' ','precision','%d');
end
